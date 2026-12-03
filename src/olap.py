"""
DuckDB se Parquet files ko query karta hai aur performance measure karta hai.
"""
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PARQUET_DIR = ROOT / "data" / "parquet"
DB_PATH = ROOT / "data" / "finops.duckdb"


def timed_query(con, label: str, sql: str):
    start = time.time()
    result = con.execute(sql).fetchdf()
    elapsed = time.time() - start
    print(f"\n[{label}] ({elapsed:.3f} sec)")
    print(result.to_string(index=False))
    return elapsed


def main():
    con = duckdb.connect(str(DB_PATH))

    aws_path = (PARQUET_DIR / "aws_cur.parquet").as_posix()
    azure_path = (PARQUET_DIR / "azure_billing.parquet").as_posix()

    con.execute(f"CREATE OR REPLACE TABLE aws_cur AS SELECT * FROM read_parquet('{aws_path}')")
    con.execute(f"CREATE OR REPLACE TABLE azure_billing AS SELECT * FROM read_parquet('{azure_path}')")

    row_counts = con.execute(
        "SELECT (SELECT COUNT(*) FROM aws_cur) AS aws_rows, "
        "(SELECT COUNT(*) FROM azure_billing) AS azure_rows"
    ).fetchdf()
    print("Rows loaded:")
    print(row_counts.to_string(index=False))

    timed_query(
        con,
        "AWS: monthly cost by service",
        """
        SELECT
            DATE_TRUNC('month', CAST("lineItem/UsageStartDate" AS TIMESTAMP)) AS month,
            "lineItem/ProductCode" AS service,
            ROUND(SUM("lineItem/UnblendedCost"), 2) AS total_cost
        FROM aws_cur
        GROUP BY 1, 2
        ORDER BY 1, 2
        """,
    )

    timed_query(
        con,
        "Azure: monthly cost by service",
        """
        SELECT
            DATE_TRUNC('month', CAST("Date" AS DATE)) AS month,
            "ServiceName" AS service,
            ROUND(SUM("Cost"), 2) AS total_cost
        FROM azure_billing
        GROUP BY 1, 2
        ORDER BY 1, 2
        """,
    )

    con.close()
    print(f"\nDuckDB file saved: {DB_PATH}")


if __name__ == "__main__":
    main()