"""
Test check karne ke liye unit_economics_daily ki ek row ka allocated_cost badhata hai.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "finops.duckdb"


def main():
    con = duckdb.connect(str(DB_PATH))
    con.execute("""
        UPDATE main.unit_economics_daily
        SET allocated_cost = allocated_cost + 5000
        WHERE charge_date = (SELECT MIN(charge_date) FROM main.unit_economics_daily)
          AND plan_tier = 'Free'
    """)
    print("Ek row ka allocated_cost 5000 badha diya.")
    con.close()


if __name__ == "__main__":
    main()