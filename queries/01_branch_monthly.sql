-- (a) Filial üzrə aylıq hadisə sayı və gəlir (CTE ilə)
-- Parametrlər: :start_date, :end_date (dim_date.full_date aralığı)
WITH monthly AS (
    SELECT
        b.branch_name,
        d.year,
        d.month,
        COUNT(*)            AS events,
        SUM(f.quantity)     AS items,
        SUM(f.revenue)      AS revenue
    FROM fact_loan f
    JOIN dim_date   d ON d.date_key = f.date_key
    JOIN dim_branch b ON b.branch_key = f.branch_key
    WHERE d.full_date >= CAST(:start_date AS DATE)
      AND d.full_date <= CAST(:end_date   AS DATE)
    GROUP BY b.branch_name, d.year, d.month
)
SELECT
    branch_name,
    printf('%04d-%02d', year, month) AS month,
    events,
    items,
    ROUND(revenue, 2) AS revenue
FROM monthly
ORDER BY branch_name, year, month;
