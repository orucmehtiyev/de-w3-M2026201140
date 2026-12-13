-- (c) Filial üzrə aylıq gəlir artımı (LAG)
-- Parametrlər: :start_date, :end_date
WITH monthly AS (
    SELECT
        b.branch_name,
        d.year,
        d.month,
        SUM(f.revenue) AS revenue
    FROM fact_loan f
    JOIN dim_date   d ON d.date_key = f.date_key
    JOIN dim_branch b ON b.branch_key = f.branch_key
    WHERE d.full_date >= CAST(:start_date AS DATE)
      AND d.full_date <= CAST(:end_date   AS DATE)
    GROUP BY b.branch_name, d.year, d.month
),
with_prev AS (
    SELECT
        *,
        LAG(revenue) OVER (PARTITION BY branch_name ORDER BY year, month) AS prev_revenue
    FROM monthly
)
SELECT
    branch_name,
    printf('%04d-%02d', year, month) AS month,
    ROUND(revenue, 2)                                  AS revenue,
    ROUND(prev_revenue, 2)                             AS prev_revenue,
    ROUND(100.0 * (revenue - prev_revenue) / prev_revenue, 2) AS growth_pct
FROM with_prev
ORDER BY branch_name, year, month;
