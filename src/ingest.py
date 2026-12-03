"""
Raw CSV files ko Parquet format mein convert karta hai.
Input:  data/raw/aws_cur.csv, data/raw/azure_billing.csv
Output: data/parquet/aws_cur.parquet, data/parquet/azure_billing.parquet
"""
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PARQUET_DIR = ROOT / "data" / "parquet"

FILES = ["aws_cur", "azure_billing"]


def csv_to_parquet(name: str) -> None:
    csv_path = RAW_DIR / f"{name}.csv"
    parquet_path = PARQUET_DIR / f"{name}.parquet"

    start = time.time()
    df = pd.read_csv(csv_path)
    df.to_parquet(parquet_path, index=False, engine="pyarrow", compression="snappy")
    elapsed = time.time() - start

    csv_mb = csv_path.stat().st_size / 1_048_576
    parquet_mb = parquet_path.stat().st_size / 1_048_576

    print(f"{name}: {len(df):,} rows")
    print(f"  CSV     : {csv_mb:.1f} MB")
    print(f"  Parquet : {parquet_mb:.1f} MB")
    print(f"  Time    : {elapsed:.2f} sec")


def main():
    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        csv_to_parquet(name)


if __name__ == "__main__":
    main()