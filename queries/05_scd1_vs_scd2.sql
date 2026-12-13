-- (e) Filial üzrə gəlir: SCD2 (tarixi versiya) vs SCD1 (cari filial)
-- SCD2: hər fakt öz tarixində qüvvədə olan oxucu versiyasına qoşulur.
-- SCD1: bütün faktlar oxucunun cari (is_current) filialına aid edilir.
WITH scd2 AS (
    SELECT
        b.branch_name,
        SUM(f.revenue) AS revenue_scd2,
        COUNT(*)       AS events_scd2
    FROM fact_loan f
    JOIN dim_reader r ON r.reader_key = f.reader_key
    JOIN dim_branch b ON b.branch_key = r.branch_key
    GROUP BY b.branch_name
),
scd1 AS (
    SELECT
        b.branch_name,
        SUM(f.revenue) AS revenue_scd1,
        COUNT(*)       AS events_scd1
    FROM fact_loan f
    JOIN dim_reader r ON r.reader_key = f.reader_key
    JOIN dim_reader c ON c.reader_id = r.reader_id AND c.is_current
    JOIN dim_branch b ON b.branch_key = c.branch_key
    GROUP BY b.branch_name
)
SELECT
    s2.branch_name,
    s2.events_scd2,
    ROUND(s2.revenue_scd2, 2)                    AS revenue_scd2,
    ROUND(s1.revenue_scd1, 2)                    AS revenue_scd1,
    ROUND(s2.revenue_scd2 - s1.revenue_scd1, 2)  AS diff_scd2_minus_scd1
FROM scd2 s2
JOIN scd1 s1 ON s1.branch_name = s2.branch_name
ORDER BY s2.branch_name;
