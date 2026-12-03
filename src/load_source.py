"""
focus_billing.parquet ko dbt ke liye DuckDB table mein load karta hai.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "finops.duckdb"
PARQUET_PATH = (ROOT / "data" / "parquet" / "focus_billing.parquet").as_posix()


def main():
    con = duckdb.connect(str(DB_PATH))
    con.execute(f"""
        CREATE OR REPLACE TABLE focus_billing AS
        SELECT * FROM read_parquet('{PARQUET_PATH}')
    """)
    count = con.execute("SELECT COUNT(*) FROM focus_billing").fetchone()[0]
    print(f"focus_billing table loaded. Rows: {count:,}")
    con.close()


if __name__ == "__main__":
    main()