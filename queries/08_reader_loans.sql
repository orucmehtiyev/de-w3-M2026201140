-- Əlavə: bir oxucunun bütün götürmələri (point lookup)
-- Parametr: :reader_id
-- Bu sorğu indeksin selektiv axtarışda verdiyi qazancı göstərmək üçün istifadə olunur.
SELECT
    d.full_date,
    b.branch_name,
    i.title,
    f.quantity,
    ROUND(f.revenue, 2) AS revenue
FROM fact_loan f
JOIN dim_reader r ON r.reader_key = f.reader_key
JOIN dim_date   d ON d.date_key   = f.date_key
JOIN dim_book   i ON i.book_key   = f.book_key
JOIN dim_branch b ON b.branch_key = f.branch_key
WHERE r.reader_id = :reader_id
ORDER BY d.full_date, f.event_id;
