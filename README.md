# FinOpsFlow: Cloud Cost Intelligence & Unit Economics Engine

A data pipeline and dashboard that normalizes AWS and Azure billing data into a single FOCUS-style schema, models daily cost with dbt, allocates cloud spend to plan tiers to compute cost per user, and flags cost spikes with Isolation Forest.

**Business question:** *"How much cloud cost did it take to serve one premium user yesterday?"*

---

**Live demo:**
- Dashboard: https://abhisheknimaje435.github.io/finopsflow/
- Team → tier → cost per user (Sankey): https://abhisheknimaje435.github.io/finopsflow/sankey.html

---

## Architecture

```
generate_data.py ──► aws_cur.csv, azure_billing.csv (synthetic, 10M rows each)
        │
   ingest.py ──► Parquet (snappy)
        │
   normalize.py ──► focus_billing.parquet (AWS + Azure, one schema, 20M rows)
        │
   DuckDB (finops.duckdb)
        │
   dbt-duckdb
     ├── daily_cost_by_service   (day × provider × service)
     ├── daily_cost_by_account   (day × provider × account × category)
     └── unit_economics_daily    (cost allocated to plan tiers → cost per user)
        │
   team_tier_economics.py ──► team_tier_cost (team × tier matrix, reconciled by IPF)
        │
   export_dashboard_data.py ──► dashboard/data.js
        │
   index.html (4 charts) · sankey.html (team → tier → cost per user)
   anomaly_detection.py ──► cost_anomalies table + alerts.json
```

---

## Key Results

**1. Normalization audit (PASS)**
AWS `AmazonEC2` and Azure `Virtual Machines` both map to `ServiceCategory = Compute` in the same schema, with zero unmapped rows.

**2. Performance (10 million rows per cloud)**

| Query (monthly SUM by service) | Time |
|---|---|
| AWS | 0.236 sec |
| Azure | 0.141 sec |

Parquet also cut storage size: AWS CSV 778 MB → Parquet 174 MB; Azure CSV 639 MB → Parquet 96 MB.

**3. Cost per user by plan tier (average, Q1 2026)**

| Tier | Avg cost per user (USD) |
|---|---|
| Enterprise | 26.80 |
| Premium | 8.04 |
| Free | 2.68 |

The ratio is about 1 : 3 : 10, which matches the allocation weights (see Assumptions).

**4. Cost split by service category**

Databases 52%, Compute 44.4%, Storage 3.5%.

**5. Team-to-tier spend flow**
The Sankey runs Total Cloud Spend → Team → Plan Tier → Cost per User. The team × tier matrix is reconciled with both the team totals (from billing tags) and the tier totals (from the allocation), so every row and column sums to the actual cost.

**6. Anomaly detection**
Isolation Forest was run per provider and service series, with a 1.3x minimum-spike filter. An injected 40% spike on `2026-02-15` (AWS EC2) was detected at **1.39x** (cost 49,238.90 vs. a median of ~35,400). No false alerts were raised on the remaining data after the filter was applied.

**7. dbt tests**
Generic tests (`not_null`, `accepted_values`) plus custom singular tests (`assert_no_negative_cost`, `assert_allocation_sums_to_total`). Each custom test was deliberately failed with injected bad data to confirm it catches the error, then restored.

---

## Screenshots

### Dashboard: upper section
Daily cost (AWS vs Azure) and average cost per user by tier.

![Dashboard upper section](docs/screenshots/dashboard_index_top.png)

### Dashboard: lower section
Cost by service category and daily cost per user by tier.

![Dashboard lower section](docs/screenshots/dashboard_index_bottom.png)

### Team → tier → cost per user (Sankey)

![Sankey diagram](docs/screenshots/dashboard_sankey.png)

### Anomaly detection
Isolation Forest flagging the injected 40% spike on 2026-02-15 (AWS EC2) at 1.39x.

![Anomaly detection output](docs/screenshots/anomaly_detection.png)

---

## Assumptions and Limitations

- **Synthetic data:** Billing and DAU data are generated, not real. Cost ranges per service are hand-picked to look realistic.
- **Tier weights are an assumption:** Free = 1, Premium = 3, Enterprise = 10. Cost is split across tiers by these weights on each day. The true per-user cost would need real per-tier resource usage data.
- **Team-to-tier link is an assumption:** Each team's starting tier mix (for example, checkout leans Enterprise, search leans Free) is hand-set. Iterative proportional fitting then matches the team totals and tier totals exactly, so the matrix reconciles with the cost data. The real split would need per-team tier usage data.
- **Simplified stack:** Dashboards use Plotly in static HTML, not Apache Superset or React. The OLAP engine is DuckDB, not ClickHouse. Spark and Databricks are not used.
- **Anomaly threshold:** The 1.3x minimum ratio was chosen by hand. It works for this data, but it would need tuning on real billing data.

---

## How to Run

```powershell
# 1. Setup
python -m venv venv
venv\Scripts\activate
pip install pandas numpy pyarrow duckdb scikit-learn dbt-core dbt-duckdb

# 2. Data pipeline
python src\generate_data.py
python src\ingest.py
python src\normalize.py
python src\audit.py
python src\load_source.py
python src\generate_dau.py

# 3. dbt models and tests
cd finops_dbt
dbt run
dbt test
cd ..

# 4. Team-to-tier matrix, anomaly detection, dashboard
python src\team_tier_economics.py
python src\anomaly_detection.py
python src\export_dashboard_data.py
# Open dashboard\index.html and dashboard\sankey.html in a browser
```

---

## Project Structure

```
finopsflow/
├── src/                  # Python: data generation, ingest, normalize, audit, team-tier, anomaly, export
├── data/                 # raw CSVs, parquet files, finops.duckdb (gitignored)
├── finops_dbt/           # dbt project: models, tests
│   ├── models/
│   └── tests/
├── dashboard/            # index.html, sankey.html, data.js
├── docs/                 # GitHub Pages copy of dashboard + screenshots/
└── README.md
```

---

## What I Learned

- Normalizing two cloud billing schemas into one standard (FOCUS) before any analysis
- Writing dbt models and tests, and verifying tests by failing them on purpose
- Allocating shared cost to business units with a weighted, auditable rule
- Reconciling a team × tier matrix to two sets of totals with iterative proportional fitting
- Using Isolation Forest for time-series spike detection, and why a business threshold is still needed on top of it
