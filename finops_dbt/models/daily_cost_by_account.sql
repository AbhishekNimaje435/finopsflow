{{ config(materialized='table') }}

SELECT
    CAST(ChargePeriodStart AS DATE)  AS charge_date,
    ProviderName                     AS provider,
    SubAccountId                     AS sub_account_id,
    ServiceCategory                  AS service_category,
    COUNT(*)                         AS line_items,
    ROUND(SUM(BilledCost), 2)        AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2)     AS total_effective_cost
FROM {{ source('raw', 'focus_billing') }}
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 3, 4