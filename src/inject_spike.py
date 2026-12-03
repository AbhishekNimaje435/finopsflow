"""
Test ke liye ek jaanboojhkar cost spike daalta hai (deployment jaisa 40% jump).
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "finops.duckdb"


def main():
    con = duckdb.connect(str(DB_PATH))
    con.execute("""
        UPDATE main.daily_cost_by_service
        SET total_effective_cost = total_effective_cost * 1.4
        WHERE charge_date = DATE '2026-02-15'
          AND provider = 'AWS'
          AND service_name = 'AmazonEC2'
    """)
    print("Spike injected: AWS AmazonEC2 on 2026-02-15 (+40%)")
    con.close()


if __name__ == "__main__":
    main()