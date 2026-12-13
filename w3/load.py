"""OLTP CSV-lərini ulduz sxeminə yükləyir (Python + SQLAlchemy).

Sxem (DDL) → ölçülər → fakt. Yazmalar SQLAlchemy `to_sql` ilə, sorğular
`text()` + bind parametrlərlə icra olunur.
"""

from __future__ import annotations

import json

import duckdb
import pandas as pd
from sqlalchemy import create_engine, text

from w3.config import (
    ARTIFACTS,
    BRANCHES,
    DB_PATH,
    RAW_CHANGES,
    RAW_EVENTS,
    RAW_ITEMS,
    RAW_PEOPLE,
    SCHEMA_SQL,
    ensure_dirs,
)
from w3.scd2 import build_reader_dim

MONTHS = [
    "yanvar", "fevral", "mart", "aprel", "may", "iyun",
    "iyul", "avqust", "sentyabr", "oktyabr", "noyabr", "dekabr",
]


def build_branch_dim() -> pd.DataFrame:
    return pd.DataFrame(
        {"branch_key": range(1, len(BRANCHES) + 1), "branch_name": BRANCHES}
    )


def build_book_dim(items: pd.DataFrame) -> tuple[pd.DataFrame, dict[int, int]]:
    items = items.sort_values("item_id").reset_index(drop=True)
    dim = pd.DataFrame(
        {
            "book_key": range(1, len(items) + 1),
            "book_id": items["item_id"],
            "title": items["title"],
            "category": items["category"],
            "price": items["price"].round(2),
        }
    )
    return dim, dict(zip(dim["book_id"], dim["book_key"]))


def build_date_dim(events: pd.DataFrame) -> pd.DataFrame:
    dates = pd.date_range(events["event_date"].min(), events["event_date"].max(), freq="D")
    return pd.DataFrame(
        {
            "date_key": [int(d.strftime("%Y%m%d")) for d in dates],
            "full_date": [d.date() for d in dates],
            "year": dates.year,
            "month": dates.month,
            "day": dates.day,
            "quarter": dates.quarter,
            "month_name": [MONTHS[m - 1] for m in dates.month],
            "weekday": dates.weekday,
            "is_weekend": dates.weekday >= 5,
        }
    )


def build_facts(
    events: pd.DataFrame,
    readers: pd.DataFrame,
    books: pd.DataFrame,
    book_key: dict[int, int],
    branches: pd.DataFrame,
) -> pd.DataFrame:
    events = events.sort_values(["event_date", "event_id"]).reset_index(drop=True)
    versions = readers.sort_values("valid_from").reset_index(drop=True)

    merged = pd.merge_asof(
        events,
        versions[["reader_id", "reader_key", "valid_from", "valid_to"]].rename(
            columns={"reader_id": "person_id"}
        ),
        left_on="event_date",
        right_on="valid_from",
        by="person_id",
        direction="backward",
    )
    assert merged["reader_key"].notna().all(), "hadisə üçün SCD2 versiyası tapılmadı"
    unmatched = merged["valid_to"].notna() & (merged["event_date"] > merged["valid_to"])
    assert not unmatched.any(), "hadisə bağlanmış versiyadan sonraya düşür"

    prices = books.set_index("book_key")["price"]
    branch_key = dict(zip(branches["branch_name"], branches["branch_key"]))

    fact = pd.DataFrame(
        {
            "loan_key": range(1, len(merged) + 1),
            "event_id": merged["event_id"],
            "reader_key": merged["reader_key"].astype(int),
            "book_key": merged["item_id"].map(book_key).astype(int),
            "branch_key": merged["branch"].map(branch_key).astype(int),
            "date_key": merged["event_date"].dt.strftime("%Y%m%d").astype(int),
            "quantity": merged["quantity"].astype(int),
            "revenue": (merged["item_id"].map(book_key).map(prices) * merged["quantity"]).round(2),
        }
    )
    assert fact["book_key"].notna().all(), "kitab açarları tapılmadı"
    return fact


def write_schema() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    try:
        con.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
    finally:
        con.close()


def main() -> dict[str, int]:
    ensure_dirs()
    people = pd.read_csv(RAW_PEOPLE)
    items = pd.read_csv(RAW_ITEMS)
    events = pd.read_csv(RAW_EVENTS, parse_dates=["event_date"])
    changes = pd.read_csv(RAW_CHANGES)

    branches = build_branch_dim()
    books, book_key = build_book_dim(items)
    dates = build_date_dim(events)
    readers = build_reader_dim()
    readers["branch_key"] = readers["branch"].map(
        dict(zip(branches["branch_name"], branches["branch_key"]))
    )
    readers = readers[["reader_key", "reader_id", "name", "branch_key", "plan", "valid_from", "valid_to", "is_current"]]

    fact = build_facts(events, readers, books, book_key, branches)

    readers["valid_from"] = readers["valid_from"].dt.date
    readers["valid_to"] = [None if pd.isna(v) else v.date() for v in readers["valid_to"]]

    write_schema()
    engine = create_engine(f"duckdb:///{DB_PATH}")
    with engine.begin() as conn:
        dates.to_sql("dim_date", conn, if_exists="append", index=False)
        branches.to_sql("dim_branch", conn, if_exists="append", index=False)
        books.to_sql("dim_book", conn, if_exists="append", index=False)
        readers.to_sql("dim_reader", conn, if_exists="append", index=False)
        fact.to_sql("fact_loan", conn, if_exists="append", index=False)
        conn.execute(text("ANALYZE"))

    engine.dispose()

    counts = {
        "dim_date": len(dates),
        "dim_branch": len(branches),
        "dim_book": len(books),
        "dim_reader": len(readers),
        "fact_loan": len(fact),
        "reader_versions_added": len(readers) - len(people),
        "changes_rows": len(changes),
    }
    (ARTIFACTS / "row_counts.json").write_text(
        json.dumps(counts, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(json.dumps(counts, ensure_ascii=False, indent=2))
    print(f"Baza: {DB_PATH}")
    return counts


if __name__ == "__main__":
    main()
