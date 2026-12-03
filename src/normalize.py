"""
AWS aur Azure billing data ko ek common FOCUS-style schema mein convert karta hai.
Input : data/parquet/aws_cur.parquet, data/parquet/azure_billing.parquet
Output: data/parquet/focus_billing.parquet
"""
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PARQUET_DIR = ROOT / "data" / "parquet"
AWS_PATH = (PARQUET_DIR / "aws_cur.parquet").as_posix()
AZURE_PATH = (PARQUET_DIR / "azure_billing.parquet").as_posix()
OUT_PATH = (PARQUET_DIR / "focus_billing.parquet").as_posix()

AWS_SQL = f"""
SELECT
    'AWS'                                    AS ProviderName,
    CAST("lineItem/UsageStartDate" AS TIMESTAMP) AS ChargePeriodStart,
    "lineItem/UsageAccountId"                AS SubAccountId,
    "lineItem/ProductCode"                   AS ServiceName,
    CASE
        WHEN "lineItem/ProductCode" IN ('AmazonEC2', 'AWSLambda') THEN 'Compute'
        WHEN "lineItem/ProductCode" = 'AmazonS3'                  THEN 'Storage'
        WHEN "lineItem/ProductCode" = 'AmazonRDS'                 THEN 'Databases'
    END                                      AS ServiceCategory,
    "product/region"                         AS RegionName,
    "lineItem/UnblendedCost"                 AS BilledCost,
    "lineItem/UnblendedCost"                 AS EffectiveCost,
    'USD'                                    AS BillingCurrency,
    "resourceTags/user:team"                 AS Tags
FROM read_parquet('{AWS_PATH}')
"""

AZURE_SQL = f"""
SELECT
    'Azure'                                  AS ProviderName,
    CAST("Date" AS TIMESTAMP)                AS ChargePeriodStart,
    "SubscriptionGuid"                       AS SubAccountId,
    "ServiceName"                            AS ServiceName,
    CASE
        WHEN "ServiceName" IN ('Virtual Machines', 'Functions') THEN 'Compute'
        WHEN "ServiceName" = 'Storage'                          THEN 'Storage'
        WHEN "ServiceName" = 'SQL Database'                     THEN 'Databases'
    END                                      AS ServiceCategory,
    "ResourceLocation"                       AS RegionName,
    "Cost"                                   AS BilledCost,
    "Cost"                                   AS EffectiveCost,
    "BillingCurrency"                        AS BillingCurrency,
    "Tags"                                   AS Tags
FROM read_parquet('{AZURE_PATH}')
"""


def main():
    start = time.time()
    con = duckdb.connect()

    con.execute(f"""
        COPY (
            {AWS_SQL}
            UNION ALL
            {AZURE_SQL}
        ) TO '{OUT_PATH}' (FORMAT PARQUET)
    """)

    elapsed = time.time() - start
    print(f"FOCUS file saved: {OUT_PATH}")
    print(f"Time: {elapsed:.2f} sec")

    print("\nSample rows (AWS aur Azure ek hi schema mein):")
    sample = con.execute(f"""
        SELECT * FROM read_parquet('{OUT_PATH}')
        USING SAMPLE 4 ROWS
    """).fetchdf()
    print(sample.to_string(index=False))

    print("\nRows per provider:")
    counts = con.execute(f"""
        SELECT ProviderName, COUNT(*) AS rows
        FROM read_parquet('{OUT_PATH}')
        GROUP BY ProviderName
    """).fetchdf()
    print(counts.to_string(index=False))

    con.close()


if __name__ == "__main__":
    main()