-- (4) Ən çox dəyişikliyə məruz qalan şəxsin bütün SCD2 versiyaları
-- Ən çox versiya sayı RANK() ilə tapılır; bərabərlik varsa bütün liderlər göstərilir.
WITH version_counts AS (
    SELECT
        reader_id,
        COUNT(*) AS versions
    FROM dim_reader
    GROUP BY reader_id
),
top_readers AS (
    SELECT
        reader_id,
        versions,
        RANK() OVER (ORDER BY versions DESC) AS rnk
    FROM version_counts
)
SELECT
    r.reader_id,
    r.name,
    b.branch_name,
    r.plan,
    r.valid_from,
    r.valid_to,
    r.is_current,
    t.versions AS total_versions
FROM dim_reader r
JOIN top_readers t
  ON t.reader_id = r.reader_id
 AND t.rnk = 1
JOIN dim_branch b
  ON b.branch_key = r.branch_key
ORDER BY r.reader_id, r.valid_from;
