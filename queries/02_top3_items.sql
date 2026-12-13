-- (b) Hər ayın top-3 elementi (DENSE_RANK)
-- Parametr: :year
-- DENSE_RANK seçildi: bərabər gəlirli elementlər eyni yeri tutur və növbəti
-- element nömrəni "atlamır" (RANK ilə 1,1,3 ola bilər və top-3-də yalnız 2
-- element qalar). Bizə "ən yaxşı 3 fərqli element" lazımdır.
-- DuckDB-nin QUALIFY bəndi pəncərə funksiyasının nəticəsini alt sorğusuz filtrləyir.
WITH item_month AS (
    SELECT
        d.year,
        d.month,
        i.book_key,
        i.title,
        SUM(f.revenue)  AS revenue,
        SUM(f.quantity) AS items
    FROM fact_loan f
    JOIN dim_date d ON d.date_key = f.date_key
    JOIN dim_book i ON i.book_key = f.book_key
    WHERE d.year = :year
    GROUP BY d.year, d.month, i.book_key, i.title
)
SELECT
    year,
    month,
    DENSE_RANK() OVER (PARTITION BY year, month ORDER BY revenue DESC) AS rnk,
    title,
    ROUND(revenue, 2) AS revenue,
    items
FROM item_month
QUALIFY rnk <= 3
ORDER BY year, month, rnk, title;
