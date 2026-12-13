"""Bütün SQL fayllarını parametrli şəkildə icra edir və nəticələri saxlayır.

Heç bir sorğu f-string/sətir birləşdirmə ilə yığılmır: SQL fayl `text()` ilə
bağlanır, dəyərlər bind parametrləri kimi ötürülür.
"""

from __future__ import annotations

import json
import time

import pandas as pd
from sqlalchemy import create_engine, text

from w3.config import DB_PATH, QUERIES_DIR, RESULTS, ensure_dirs

DEFAULT_START = "2026-01-01"
DETAIL_START = "2026-08-01"
DETAIL_END = "2026-08-31"


def build_params(
    name: str, end_date: str, top_branch: str, top_reader: int
) -> dict[str, object]:
    table: dict[str, dict[str, object]] = {
        "01_branch_monthly.sql": {"start_date": DEFAULT_START, "end_date": end_date},
        "02_top3_items.sql": {"year": 2026},
        "03_branch_growth.sql": {"start_date": DEFAULT_START, "end_date": end_date},
        "04_unused_items.sql": {},
        "05_scd1_vs_scd2.sql": {},
        "06_branch_month_detail.sql": {
            "branch_name": top_branch,
            "start_date": DETAIL_START,
            "end_date": DETAIL_END,
        },
        "07_most_changed_versions.sql": {},
        "08_reader_loans.sql": {"reader_id": top_reader},
    }
    return table[name]


def main() -> dict[str, dict[str, object]]:
    ensure_dirs()
    engine = create_engine(f"duckdb:///{DB_PATH}")
    summary: dict[str, dict[str, object]] = {}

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

        for path in sorted(QUERIES_DIR.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            bind = build_params(path.name, end_date, top_branch, top_reader)

            started = time.perf_counter()
            df = pd.read_sql(text(sql), conn, params=bind)
            elapsed = time.perf_counter() - started

            df.to_csv(RESULTS / f"{path.stem}.csv", index=False, encoding="utf-8")
            summary[path.name] = {
                "rows": int(len(df)),
                "seconds": round(elapsed, 4),
                "params": bind,
            }

            print(f"\n=== {path.name} | {len(df)} sətir | {elapsed * 1000:.1f} ms ===")
            print(df.head(10).to_string(index=False))

    (RESULTS / "timings.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    engine.dispose()
    return summary


if __name__ == "__main__":
    main()
