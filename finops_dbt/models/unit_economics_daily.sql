{{ config(materialized='table') }}

WITH daily_cost AS (
    SELECT
        charge_date,
        SUM(total_effective_cost) AS total_cost
    FROM {{ ref('daily_cost_by_service') }}
    GROUP BY charge_date
),

usage AS (
    SELECT
        charge_date,
        plan_tier,
        active_users,
        active_users * CASE plan_tier
            WHEN 'Free' THEN 1
            WHEN 'Premium' THEN 3
            WHEN 'Enterprise' THEN 10
        END AS weighted_users
    FROM {{ source('raw', 'daily_active_users') }}
),

weighted_totals AS (
    SELECT
        charge_date,
        SUM(weighted_users) AS total_weighted_users
    FROM usage
    GROUP BY charge_date
)

SELECT
    u.charge_date,
    u.plan_tier,
    u.active_users,
    ROUND(c.total_cost * u.weighted_users / t.total_weighted_users, 2) AS allocated_cost,
    ROUND(c.total_cost * u.weighted_users / t.total_weighted_users / u.active_users, 4) AS cost_per_user
FROM usage u
JOIN weighted_totals t ON u.charge_date = t.charge_date
JOIN daily_cost c      ON u.charge_date = c.charge_date