"""
daily_cost_by_service table ko focus_billing se dobara banata hai.
Ye wahi SQL hai jo dbt model daily_cost_by_service.sql mein hai.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "finops.duckdb"

REBUILD_SQL = """
CREATE OR REPLACE TABLE main.daily_cost_by_service AS
SELECT
    CAST(ChargePeriodStart AS DATE)     AS charge_date,
    ProviderName                        AS provider,
    ServiceCategory                     AS service_category,
    ServiceName                         AS service_name,
    COUNT(*)                            AS line_items,
    ROUND(SUM(BilledCost), 2)           AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2)        AS total_effective_cost
FROM main.focus_billing
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 3, 4
"""


def main():
    con = duckdb.connect(str(DB_PATH))
    con.execute(REBUILD_SQL)

    rows = con.execute("""
        SELECT COUNT(*) FROM main.daily_cost_by_service
    """).fetchone()[0]

    spike_day = con.execute("""
        SELECT total_effective_cost FROM main.daily_cost_by_service
        WHERE provider = 'AWS' AND service_name = 'AmazonEC2'
          AND charge_date = DATE '2026-02-15'
    """).fetchone()[0]

    con.close()
    print(f"daily_cost_by_service rebuilt. Rows: {rows}")
    print(f"2026-02-15 AWS AmazonEC2 cost now: {spike_day}")


if __name__ == "__main__":
    main()