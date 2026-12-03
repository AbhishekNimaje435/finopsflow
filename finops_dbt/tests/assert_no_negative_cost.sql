-- Test fail hota hai agar koi row mein total_effective_cost negative ho
SELECT *
FROM {{ ref('daily_cost_by_service') }}
WHERE total_effective_cost < 0