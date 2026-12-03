-- Test fail hota hai agar kisi din ka allocated_cost total cost se match na kare
WITH allocated AS (
    SELECT charge_date, SUM(allocated_cost) AS allocated_total
    FROM {{ ref('unit_economics_daily') }}
    GROUP BY charge_date
),

actual AS (
    SELECT charge_date, SUM(total_effective_cost) AS actual_total
    FROM {{ ref('daily_cost_by_service') }}
    GROUP BY charge_date
)

SELECT a.charge_date, a.allocated_total, b.actual_total
FROM allocated a
JOIN actual b USING (charge_date)
WHERE ABS(a.allocated_total - b.actual_total) > 1.0