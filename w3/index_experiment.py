"""Tapşırıq 5(f) — indeksdən əvvəl/sonra EXPLAIN ANALYZE.

Üç fərqli iş yükü ölçülür:

1. `01_branch_monthly.sql` — ən yavaş sorğu: bütün fakt üzrə filial × ay aqreqasiyası.
2. `06_branch_month_detail.sql` — bir filial + bir ay (seleptiv aralıq).
3. `08_reader_loans.sql` — bir oxucunun bütün götürmələri (point lookup).

Nəticə: DuckDB sütun əsaslı analitik skanda tam cədvəl skanı üstün tutur; ART indeksi
yalnız point lookup-da planı `Index Scan`-ə çevirir və vaxtı azaldır. Hər vəziyyətdə
5 icra ölçülür, orta və minimum göstərilir.
"""

from __future__ import annotations

import json
import time

import duckdb
from sqlalchemy import create_engine, text

from w3.config import ARTIFACTS, DB_PATH, QUERIES_DIR

RUNS = 15
INDEXES = [
    "CREATE INDEX idx_fact_reader ON fact_loan(reader_key)",
    "CREATE INDEX idx_fact_date ON fact_loan(date_key)",
    "CREATE INDEX idx_fact_branch_date ON fact_loan(branch_key, date_key)",
    "CREATE INDEX idx_dim_date_full ON dim_date(full_date)",
]


def bind(sql: str, **params: object) -> str:
    for key, value in params.items():
        literal = f"'{value}'" if isinstance(value, str) else str(value)
        sql = sql.replace(f":{key}", literal)
    return sql.rstrip().rstrip(";")


def time_query(con: duckdb.DuckDBPyConnection, sql: str) -> list[float]:
    con.execute(sql).fetchall()  # istiləşmə (cold cache effektini azaldır)
    times = []
    for _ in range(RUNS):
        started = time.perf_counter()
        con.execute(sql).fetchall()
        times.append(round(time.perf_counter() - started, 4))
    return times


def median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def explain(con: duckdb.DuckDBPyConnection, sql: str) -> str:
    rows = con.execute("EXPLAIN ANALYZE " + sql).fetchall()
    return "\n\n".join(str(row[1]) for row in rows)


def explain_json(con: duckdb.DuckDBPyConnection, sql: str) -> str:
    """Struktur plan (vaxtsız) — planın dəyişib-dəyişmədiyini etibarlı müqayisə edir."""
    return str(con.execute("EXPLAIN (FORMAT JSON) " + sql).fetchone()[1])


def fact_scan_type(plan_json: str) -> str | None:
    import json

    nodes = json.loads(plan_json)

    def walk(items):
        for node in items:
            info = node.get("extra_info", {})
            if "fact_loan" in str(info.get("Table", "")):
                return node["name"]
            found = walk(node.get("children", []))
            if found:
                return found
        return None

    return walk(nodes)


def stats(before: list[float], after: list[float]) -> dict[str, object]:
    median_before = median(before)
    median_after = median(after)
    return {
        "before_times": before,
        "after_times": after,
        "before_median_seconds": round(median_before, 4),
        "after_median_seconds": round(median_after, 4),
        "before_min_seconds": min(before),
        "after_min_seconds": min(after),
        "speedup_median": round(median_before / median_after, 2),
    }


def main() -> dict[str, object]:
    engine = create_engine(f"duckdb:///{DB_PATH}")
    with engine.connect() as conn:
        end_date = str(conn.execute(text("SELECT MAX(full_date) FROM dim_date")).scalar())
        top_branch = str(
            conn.execute(
                text(
                    "SELECT b.branch_name FROM fact_loan f "
                    "JOIN dim_branch b ON b.branch_key = f.branch_key "
                    "GROUP BY 1 ORDER BY SUM(f.revenue) DESC LIMIT 1"
                )
            ).scalar()
        )
        top_reader = int(
            conn.execute(
                text(
                    "SELECT reader_id FROM dim_reader GROUP BY 1 "
                    "ORDER BY COUNT(*) DESC, reader_id LIMIT 1"
                )
            ).scalar()
        )
    engine.dispose()

    queries = {
        "slowest": (
            "01_branch_monthly.sql",
            bind(
                (QUERIES_DIR / "01_branch_monthly.sql").read_text(encoding="utf-8"),
                start_date="2026-01-01",
                end_date=end_date,
            ),
        ),
        "selective": (
            "06_branch_month_detail.sql",
            bind(
                (QUERIES_DIR / "06_branch_month_detail.sql").read_text(encoding="utf-8"),
                branch_name=top_branch,
                start_date="2026-08-01",
                end_date="2026-08-31",
            ),
        ),
        "point_lookup": (
            "08_reader_loans.sql",
            bind(
                (QUERIES_DIR / "08_reader_loans.sql").read_text(encoding="utf-8"),
                reader_id=top_reader,
            ),
        ),
    }

    con = duckdb.connect(str(DB_PATH))
    # Təkrar icrada "əvvəl" vəziyyətinin təmiz olmasını təmin et
    for name in [
        "idx_fact_reader",
        "idx_fact_date",
        "idx_fact_branch_date",
        "idx_dim_date_full",
    ]:
        con.execute(f"DROP INDEX IF EXISTS {name}")

    before: dict[str, list[float]] = {}
    plans_before: dict[str, str] = {}
    json_before: dict[str, str] = {}
    for key, (_, sql) in queries.items():
        before[key] = time_query(con, sql)
        plans_before[key] = explain(con, sql)
        json_before[key] = explain_json(con, sql)
        (ARTIFACTS / f"explain_{key}_before.txt").write_text(
            plans_before[key], encoding="utf-8"
        )

    for ddl in INDEXES:
        con.execute(ddl)

    after: dict[str, list[float]] = {}
    plans_after: dict[str, str] = {}
    json_after: dict[str, str] = {}
    for key, (_, sql) in queries.items():
        after[key] = time_query(con, sql)
        plans_after[key] = explain(con, sql)
        json_after[key] = explain_json(con, sql)
        (ARTIFACTS / f"explain_{key}_after.txt").write_text(
            plans_after[key], encoding="utf-8"
        )

    results: dict[str, object] = {}
    for key, (filename, _) in queries.items():
        result = {
            "query": filename,
            **stats(before[key], after[key]),
            "plan_changed": json_before[key] != json_after[key],
            "fact_scan_before": fact_scan_type(json_before[key]),
            "fact_scan_after": fact_scan_type(json_after[key]),
        }
        results[key] = result

    payload = {
        "runs": RUNS,
        "indexes": INDEXES,
        "top_branch": top_branch,
        "top_reader": top_reader,
        "results": results,
    }
    (ARTIFACTS / "index_timings.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    con.close()
    return payload


if __name__ == "__main__":
    main()
