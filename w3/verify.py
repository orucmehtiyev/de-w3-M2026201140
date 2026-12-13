"""Ulduz sxeminin bütövlük yoxlamaları (hesabat üçün `artifacts/verify.json`)."""

from __future__ import annotations

import json

import duckdb

from w3.config import ARTIFACTS, DB_PATH


def one(con: duckdb.DuckDBPyConnection, sql: str) -> object:
    return con.execute(sql).fetchone()[0]


def main() -> dict[str, object]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        checks: dict[str, object] = {}
        checks["rows"] = {
            table: one(con, f"SELECT COUNT(*) FROM {table}")
            for table in ("dim_date", "dim_branch", "dim_book", "dim_reader", "fact_loan")
        }
        checks["fk_orphans"] = one(
            con,
            """
            SELECT COUNT(*) FROM fact_loan f
            LEFT JOIN dim_reader r ON r.reader_key = f.reader_key
            LEFT JOIN dim_book b ON b.book_key = f.book_key
            LEFT JOIN dim_branch br ON br.branch_key = f.branch_key
            LEFT JOIN dim_date d ON d.date_key = f.date_key
            WHERE r.reader_key IS NULL OR b.book_key IS NULL
               OR br.branch_key IS NULL OR d.date_key IS NULL
            """,
        )
        checks["reader_current_versions"] = one(
            con, "SELECT COUNT(*) FROM dim_reader WHERE is_current"
        )
        checks["reader_ids"] = one(con, "SELECT COUNT(DISTINCT reader_id) FROM dim_reader")
        checks["max_versions"] = one(
            con, "SELECT MAX(versions) FROM (SELECT COUNT(*) versions FROM dim_reader GROUP BY reader_id)"
        )
        checks["noop_versions"] = one(
            con,
            """
            SELECT COUNT(*) FROM dim_reader v
            JOIN dim_reader prev
              ON prev.reader_id = v.reader_id
             AND prev.valid_to = v.valid_from - INTERVAL 1 DAY
            WHERE v.branch_key = prev.branch_key AND v.plan = prev.plan
            """,
        )
        checks["fact_revenue"] = round(float(one(con, "SELECT SUM(revenue) FROM fact_loan")), 2)
        checks["fact_quantity"] = int(one(con, "SELECT SUM(quantity) FROM fact_loan"))
        checks["min_revenue"] = float(one(con, "SELECT MIN(revenue) FROM fact_loan"))
        checks["date_coverage_missing"] = one(
            con,
            """
            SELECT COUNT(*) FROM fact_loan f
            LEFT JOIN dim_date d ON d.date_key = f.date_key
            WHERE d.date_key IS NULL
            """,
        )
        checks["unused_books"] = one(
            con,
            """
            SELECT COUNT(*) FROM dim_book b
            WHERE NOT EXISTS (SELECT 1 FROM fact_loan f WHERE f.book_key = b.book_key)
            """,
        )
        checks["top_month"] = [
            *con.execute(
                """
                SELECT printf('%04d-%02d', d.year, d.month) AS month,
                       COUNT(*) AS events,
                       ROUND(SUM(f.revenue), 2) AS revenue
                FROM fact_loan f JOIN dim_date d ON d.date_key = f.date_key
                GROUP BY d.year, d.month
                ORDER BY revenue DESC LIMIT 1
                """
            ).fetchone()
        ]
        checks["top_month"][2] = float(checks["top_month"][2])
        checks["top_book"] = [
            *con.execute(
                """
                SELECT i.title, COUNT(*) AS events, ROUND(SUM(f.revenue), 2) AS revenue
                FROM fact_loan f JOIN dim_book i ON i.book_key = f.book_key
                GROUP BY i.title ORDER BY revenue DESC LIMIT 1
                """
            ).fetchone()
        ]
        checks["top_book"][2] = float(checks["top_book"][2])
        checks["branch_revenue"] = [
            [branch, events, float(revenue)]
            for branch, events, revenue in con.execute(
                """
                SELECT b.branch_name, COUNT(*) AS events, ROUND(SUM(f.revenue), 2) AS revenue
                FROM fact_loan f JOIN dim_branch b ON b.branch_key = f.branch_key
                GROUP BY b.branch_name ORDER BY revenue DESC
                """
            ).fetchall()
        ]
    finally:
        con.close()

    (ARTIFACTS / "verify.json").write_text(
        json.dumps(checks, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    print(json.dumps(checks, ensure_ascii=False, indent=2, default=str))
    return checks


if __name__ == "__main__":
    main()
