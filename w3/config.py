"""Həftə 3 konfiqurasiyası — domen, yollar, parametrlər."""

from __future__ import annotations

from pathlib import Path

DISPLAY_ID = "M2026201140"
SID = "2026201140"

# generator: domains[sid % 4] — 2026201140 % 4 == 0
DOMAIN = "kitabxana"
PERSON_ENTITY = "oxucu"
ITEM_ENTITY = "kitab"
EVENT_ENTITY = "götürmə"
BRANCHES = ["Nəsimi", "Binəqədi", "Nərimanov"]

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "warehouse.duckdb"
SCHEMA_SQL = ROOT / "schema.sql"
QUERIES_DIR = ROOT / "queries"
ARTIFACTS = ROOT / "artifacts"
RESULTS = ARTIFACTS / "results"
SCREENSHOTS = ROOT / "screenshots"

RAW_PEOPLE = ROOT / f"{DOMAIN}_people_{SID}.csv"
RAW_ITEMS = ROOT / f"{DOMAIN}_items_{SID}.csv"
RAW_EVENTS = ROOT / f"{DOMAIN}_events_{SID}.csv"
RAW_CHANGES = ROOT / f"{DOMAIN}_changes_{SID}.csv"

DATA_START = "2026-01-01"  # ilk hadisə tarixi; dim_date buradan başlayır


def ensure_dirs() -> None:
    for path in (ARTIFACTS, RESULTS, SCREENSHOTS):
        path.mkdir(parents=True, exist_ok=True)
