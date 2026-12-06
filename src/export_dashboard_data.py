"""
DuckDB ke models se dashboard ke liye data nikalta hai.
Output: dashboard/data.js (pandas ke bina)
"""
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "finops.duckdb"
OUT_PATH = ROOT / "dashboard" / "data.js"

QUERIES = {
    "daily_cost": """
        SELECT charge_date, provider, ROUND(SUM(total_effective_cost), 2) AS total
        FROM main.daily_cost_by_service
        GROUP BY 1, 2 ORDER BY 1, 2
    """,
    "cost_per_user_daily": """
        SELECT charge_date, plan_tier, cost_per_user
        FROM main.unit_economics_daily
        ORDER BY 1, 2
    """,
    "tier_summary": """
        SELECT plan_tier,
               ROUND(AVG(cost_per_user), 2) AS avg_cost_per_user,
               ROUND(SUM(allocated_cost), 2) AS total_allocated
        FROM main.unit_economics_daily
        GROUP BY 1 ORDER BY 1
    """,
    "category_summary": """
        SELECT service_category, ROUND(SUM(total_effective_cost), 2) AS total
        FROM main.daily_cost_by_service
        GROUP BY 1 ORDER BY 1
    """,

    "sankey_team": """
        SELECT Tags AS team, ServiceCategory AS category,
               ROUND(SUM(EffectiveCost), 2) AS total
        FROM main.focus_billing
        GROUP BY 1, 2
        ORDER BY 1, 2
    """,
        "team_tier": """
        SELECT team, plan_tier,
               ROUND(allocated_cost, 2) AS allocated_cost,
               ROUND(cost_per_user, 4) AS cost_per_user
        FROM main.team_tier_cost
        ORDER BY team, plan_tier
    """,
}


def fetch_records(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)
    data = {name: fetch_records(con, sql) for name, sql in QUERIES.items()}
    con.close()

    OUT_PATH.write_text(
        "window.DATA = " + json.dumps(data, default=str, indent=2) + ";",
        encoding="utf-8",
    )
    for name, rows in data.items():
        print(f"{name}: {len(rows)} rows")
    print(f"Saved: {OUT_PATH}")


if __name__ == "__main__":
    main()