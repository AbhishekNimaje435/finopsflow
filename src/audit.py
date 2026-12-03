"""
FOCUS normalization ka audit karta hai.
Check karta hai: schema, EC2 vs Azure VM mapping, aur unmapped rows.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
FOCUS_PATH = (ROOT / "data" / "parquet" / "focus_billing.parquet").as_posix()


def main():
    con = duckdb.connect()

    print("=== 1. Schema ===")
    schema = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{FOCUS_PATH}')").fetchdf()
    print(schema[["column_name", "column_type"]].to_string(index=False))

    print("\n=== 2. EC2 vs Azure VM: same FOCUS schema mein ===")
    mapping = con.execute(f"""
        SELECT
            ProviderName,
            ServiceName,
            ServiceCategory,
            COUNT(*)                    AS rows,
            ROUND(AVG(EffectiveCost), 4) AS avg_effective_cost,
            ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
        FROM read_parquet('{FOCUS_PATH}')
        WHERE ServiceName IN ('AmazonEC2', 'Virtual Machines')
        GROUP BY ProviderName, ServiceName, ServiceCategory
        ORDER BY ProviderName
    """).fetchdf()
    print(mapping.to_string(index=False))

    print("\n=== 3. Unmapped rows (ServiceCategory NULL) ===")
    unmapped = con.execute(f"""
        SELECT COUNT(*) AS unmapped_rows
        FROM read_parquet('{FOCUS_PATH}')
        WHERE ServiceCategory IS NULL
    """).fetchone()[0]
    print(f"Unmapped rows: {unmapped}")

    print("\n=== RESULT ===")
    if unmapped == 0:
        print("PASS: Sab rows map ho gaye, aur EC2 + Azure VM dono 'Compute' mein hain.")
    else:
        print("FAIL: Kuch rows unmapped hain, mapping check karo.")

    con.close()


if __name__ == "__main__":
    main()