"""SCD2 nəticəsini çap edir: versiya sayları və ən çox dəyişən oxucular."""

from __future__ import annotations

import duckdb

from w3.config import DB_PATH


def main() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        print("dim_reader: cəmi sətir, cari versiya, unikal oxucu")
        print(
            con.execute(
                "SELECT COUNT(*) AS versions, "
                "SUM(CASE WHEN is_current THEN 1 ELSE 0 END) AS current, "
                "COUNT(DISTINCT reader_id) AS readers FROM dim_reader"
            ).df().to_string(index=False)
        )
        print("\nƏn çox versiyası olan oxucular:")
        print(
            con.execute(
                """
                SELECT reader_id, COUNT(*) AS versions
                FROM dim_reader GROUP BY 1
                ORDER BY versions DESC, reader_id LIMIT 5
                """
            ).df().to_string(index=False)
        )
        print("\nOnların bütün versiyaları:")
        print(
            con.execute(
                """
                WITH top_readers AS (
                    SELECT reader_id FROM dim_reader GROUP BY 1
                    ORDER BY COUNT(*) DESC, reader_id LIMIT 2
                )
                SELECT r.reader_id, r.name, b.branch_name, r.plan,
                       r.valid_from, r.valid_to, r.is_current
                FROM dim_reader r
                JOIN top_readers t ON t.reader_id = r.reader_id
                JOIN dim_branch b ON b.branch_key = r.branch_key
                ORDER BY r.reader_id, r.valid_from
                """
            ).df().to_string(index=False)
        )
    finally:
        con.close()


if __name__ == "__main__":
    main()
