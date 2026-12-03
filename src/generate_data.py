"""
Mock AWS CUR aur Azure billing data generate karta hai.
Output:
  data/raw/aws_cur.csv
  data/raw/azure_billing.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_AWS_ROWS = 10_000_000
N_AZURE_ROWS = 10_000_000
START_DATE = "2026-01-01"
N_DAYS = 90

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"

rng = np.random.default_rng(SEED)

# AWS services: (naam, min cost per line, max cost per line) in USD
AWS_SERVICES = {
    "AmazonEC2": (0.05, 2.50),
    "AmazonS3": (0.001, 0.20),
    "AmazonRDS": (0.10, 3.00),
    "AWSLambda": (0.0001, 0.05),
}
AWS_ACCOUNTS = ["111111111111", "222222222222", "333333333333"]
AWS_REGIONS = ["us-east-1", "ap-south-1", "eu-west-1"]
TEAMS = ["checkout", "search", "analytics", "platform"]

# Azure services: (naam, min cost, max cost) in USD
AZURE_SERVICES = {
    "Virtual Machines": (0.08, 3.00),
    "Storage": (0.002, 0.25),
    "SQL Database": (0.12, 3.50),
    "Functions": (0.0001, 0.06),
}
AZURE_SUBSCRIPTIONS = ["aaaa-1111", "bbbb-2222", "cccc-3333"]
AZURE_LOCATIONS = ["East US", "Central India", "West Europe"]


def random_dates(n: int) -> pd.Series:
    offsets = rng.integers(0, N_DAYS, size=n)
    return pd.Timestamp(START_DATE) + pd.to_timedelta(offsets, unit="D")


def generate_aws(n: int) -> pd.DataFrame:
    services = rng.choice(list(AWS_SERVICES), size=n)
    lows = np.array([AWS_SERVICES[s][0] for s in services])
    highs = np.array([AWS_SERVICES[s][1] for s in services])

    unblended = rng.uniform(lows, highs)
    blended = unblended * rng.uniform(0.95, 1.05, size=n)

    return pd.DataFrame({
        "lineItem/UsageStartDate": random_dates(n).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lineItem/UsageAccountId": rng.choice(AWS_ACCOUNTS, size=n),
        "lineItem/ProductCode": services,
        "lineItem/UnblendedCost": unblended.round(6),
        "lineItem/BlendedCost": blended.round(6),
        "product/region": rng.choice(AWS_REGIONS, size=n),
        "resourceTags/user:team": rng.choice(TEAMS, size=n),
    })


def generate_azure(n: int) -> pd.DataFrame:
    services = rng.choice(list(AZURE_SERVICES), size=n)
    lows = np.array([AZURE_SERVICES[s][0] for s in services])
    highs = np.array([AZURE_SERVICES[s][1] for s in services])

    cost = rng.uniform(lows, highs)

    return pd.DataFrame({
        "Date": random_dates(n).strftime("%Y-%m-%d"),
        "SubscriptionGuid": rng.choice(AZURE_SUBSCRIPTIONS, size=n),
        "ServiceName": services,
        "ResourceLocation": rng.choice(AZURE_LOCATIONS, size=n),
        "Cost": cost.round(6),
        "BillingCurrency": "USD",
        "Tags": rng.choice(TEAMS, size=n),
    })


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    aws_df = generate_aws(N_AWS_ROWS)
    azure_df = generate_azure(N_AZURE_ROWS)

    aws_path = RAW_DIR / "aws_cur.csv"
    azure_path = RAW_DIR / "azure_billing.csv"

    aws_df.to_csv(aws_path, index=False)
    azure_df.to_csv(azure_path, index=False)

    print(f"AWS rows: {len(aws_df):,} -> {aws_path}")
    print(f"Azure rows: {len(azure_df):,} -> {azure_path}")


if __name__ == "__main__":
    main()