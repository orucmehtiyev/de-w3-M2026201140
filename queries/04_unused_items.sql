-- (d) Heç vaxt istifadə olunmamış elementlər (anti-join)
-- NOT EXISTS semantik olaraq LEFT JOIN ... IS NULL ilə eynidir, lakin
-- optimallaşdırıcıya erkən çıxış (semi-join) imkanı verir.
SELECT
    i.book_id,
    i.title,
    i.category,
    i.price
FROM dim_book i
WHERE NOT EXISTS (
    SELECT 1
    FROM fact_loan f
    WHERE f.book_key = i.book_key
)
ORDER BY i.book_id;
