"""
Test check karne ke liye ek row ka cost negative karta hai.
Experiment ke baad dbt run se table wapas theek ho jayegi.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "finops.duckdb"


def main():
    con = duckdb.connect(str(DB_PATH))
    con.execute("""
        UPDATE main.daily_cost_by_service
        SET total_effective_cost = -999.0
        WHERE charge_date = (SELECT MIN(charge_date) FROM main.daily_cost_by_service)
          AND provider = 'AWS'
          AND service_category = 'Compute'
          AND service_name = 'AmazonEC2'
    """)
    print("Ek row ka cost -999 kar diya.")
    con.close()


if __name__ == "__main__":
    main()