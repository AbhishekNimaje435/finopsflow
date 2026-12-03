"""
Har provider + service ke daily cost pe Isolation Forest chalata hai,
aur sirf SPIKES (median se upar) flag karta hai.
Output:
  DuckDB table: main.cost_anomalies
  data/alerts.json  (webhook ki jagah mock alert payload)
"""
import json
from pathlib import Path

import duckdb
import numpy as np
from sklearn.ensemble import IsolationForest

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "finops.duckdb"
ALERTS_PATH = ROOT / "data" / "alerts.json"

CONTAMINATION = 0.02  # ~2% points ko anomaly maana jayega
MIN_RATIO = 1.3  # median se kam se kam 1.5x spike hi alert hoga
SEED = 42


def load_series(con):
    rows = con.execute("""
        SELECT provider, service_name, charge_date, total_effective_cost
        FROM main.daily_cost_by_service
        ORDER BY provider, service_name, charge_date
    """).fetchall()

    series = {}
    for provider, service, day, cost in rows:
        series.setdefault((provider, service), []).append((day, float(cost)))
    return series


def detect_anomalies(costs):
    X = np.array(costs).reshape(-1, 1)
    model = IsolationForest(contamination=CONTAMINATION, random_state=SEED)
    labels = model.fit_predict(X)       # -1 = anomaly
    scores = model.score_samples(X)     # kam score = zyada anomalous
    return labels, scores


def main():
    con = duckdb.connect(str(DB_PATH))
    series = load_series(con)

    records = []
    for (provider, service), points in series.items():
        days = [p[0] for p in points]
        costs = [p[1] for p in points]
        median = float(np.median(costs))

        labels, scores = detect_anomalies(costs)

        for day, cost, label, score in zip(days, costs, labels, scores):
            if label == -1 and cost / median >= MIN_RATIO:  # sirf real spike
                records.append({
                    "charge_date": day,
                    "provider": provider,
                    "service_name": service,
                    "cost": round(cost, 2),
                    "median_cost": round(median, 2),
                    "ratio": round(cost / median, 2),
                    "anomaly_score": round(float(score), 4),
                })

    con.execute("""
        CREATE OR REPLACE TABLE cost_anomalies (
            charge_date DATE, provider VARCHAR, service_name VARCHAR,
            cost DOUBLE, median_cost DOUBLE, ratio DOUBLE, anomaly_score DOUBLE
        )
    """)
    if records:
        con.executemany(
            "INSERT INTO cost_anomalies VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(r["charge_date"], r["provider"], r["service_name"], r["cost"],
              r["median_cost"], r["ratio"], r["anomaly_score"]) for r in records],
        )
    con.close()

    # Mock webhook: real Slack/Teams webhook ki jagah payload file mein save hota hai
    alerts = [
        {
            "event": "cost_spike",
            "date": r["charge_date"].isoformat(),
            "provider": r["provider"],
            "service": r["service_name"],
            "cost": r["cost"],
            "ratio_vs_median": r["ratio"],
        }
        for r in records
    ]
    ALERTS_PATH.write_text(json.dumps(alerts, indent=2), encoding="utf-8")

    print(f"Anomalies detected: {len(records)}")
    for r in sorted(records, key=lambda x: x["ratio"], reverse=True)[:5]:
        print(f"  {r['charge_date']} {r['provider']:<6} {r['service_name']:<17} "
              f"cost={r['cost']:>12,.2f}  ratio={r['ratio']}x")
    print(f"Alerts saved: {ALERTS_PATH}")


if __name__ == "__main__":
    main()