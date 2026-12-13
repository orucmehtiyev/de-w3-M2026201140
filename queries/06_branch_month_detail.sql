-- Əlavə (5f üçün selektiv drill-down): bir filialın bir aylıq göstəriciləri
-- Parametrlər: :branch_name, :start_date, :end_date
-- Bu sorğu indeksin analitik skanda nə vaxt işə yaradığını göstərir.
SELECT
    b.branch_name,
    printf('%04d-%02d', d.year, d.month) AS month,
    COUNT(*)            AS events,
    SUM(f.quantity)     AS items,
    ROUND(SUM(f.revenue), 2) AS revenue
FROM fact_loan f
JOIN dim_date   d ON d.date_key = f.date_key
JOIN dim_branch b ON b.branch_key = f.branch_key
WHERE b.branch_name = :branch_name
  AND d.full_date >= CAST(:start_date AS DATE)
  AND d.full_date <= CAST(:end_date   AS DATE)
GROUP BY b.branch_name, d.year, d.month
ORDER BY month;
