"""Tapşırıq 6 — SQL injection nümayişi (yalnız lokal test bazası).

Eyni giriş iki funksiyaya verilir:

1. `search_vulnerable` — filial adını SQL sətrinə birləşdirir (f-string).
   Giriş `Nəsimi' OR '1'='1` olduqda şərt `branch_name = 'Nəsimi' OR '1'='1'`
   olur və bütün filiallar qaytarılır (autentifikasiya/baxış məhdudiyyəti bypass).
2. `search_parameterized` — SQL sabitdir, dəyər bind parametri kimi ötürülür.
   Eyni giriş sadəcə "belə filial yoxdur" nəticəsi verir.

Təhlükəsizlik qeydi: skript `warehouse.duckdb`-nin surəti olan
`artifacts/injection_demo.duckdb` üzərində işləyir; əsas bazaya heç bir yazma yoxdur.
"""

from __future__ import annotations

import shutil

import duckdb

from w3.config import ARTIFACTS, DB_PATH, ensure_dirs

DEMO_DB = ARTIFACTS / "injection_demo.duckdb"

SQL_TEMPLATE = """
SELECT b.branch_name, COUNT(*) AS events, ROUND(SUM(f.revenue), 2) AS revenue
FROM fact_loan f
JOIN dim_branch b ON b.branch_key = f.branch_key
WHERE b.branch_name = '{branch}'
GROUP BY b.branch_name
ORDER BY b.branch_name
"""

SQL_SAFE = """
SELECT b.branch_name, COUNT(*) AS events, ROUND(SUM(f.revenue), 2) AS revenue
FROM fact_loan f
JOIN dim_branch b ON b.branch_key = f.branch_key
WHERE b.branch_name = ?
GROUP BY b.branch_name
ORDER BY b.branch_name
"""

INJECTION = "Nəsimi' OR '1'='1"
LEGIT = "Nəsimi"


def search_vulnerable(con: duckdb.DuckDBPyConnection, branch: str) -> list[tuple]:
    sql = SQL_TEMPLATE.format(branch=branch)
    return con.execute(sql).fetchall()


def search_parameterized(con: duckdb.DuckDBPyConnection, branch: str) -> list[tuple]:
    return con.execute(SQL_SAFE, [branch]).fetchall()


def show(title: str, rows: list[tuple]) -> str:
    lines = [title, f"  nəticə: {len(rows)} sətir"]
    for row in rows:
        lines.append("  " + " | ".join(str(value) for value in row))
    return "\n".join(lines)


def main() -> str:
    ensure_dirs()
    shutil.copyfile(DB_PATH, DEMO_DB)

    con = duckdb.connect(str(DEMO_DB))
    try:
        sections = [
            show(f"[1] ZƏİF kod, normal giriş: {LEGIT!r}", search_vulnerable(con, LEGIT)),
            show(f"[2] ZƏİF kod, injection girişi: {INJECTION!r}", search_vulnerable(con, INJECTION)),
            show(f"[3] TƏHLÜKƏSİZ kod, normal giriş: {LEGIT!r}", search_parameterized(con, LEGIT)),
            show(f"[4] TƏHLÜKƏSİZ kod, injection girişi: {INJECTION!r}", search_parameterized(con, INJECTION)),
        ]

        tables = con.execute(
            "SELECT table_name, estimated_size FROM duckdb_tables() ORDER BY table_name"
        ).fetchall()
        sections.append(
            "Baza bütövdür (injection cədvəli silmədi):\n  "
            + ", ".join(f"{name}={size}" for name, size in tables)
        )
    finally:
        con.close()

    report = "\n\n".join(sections)
    (ARTIFACTS / "sql_injection_demo.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    print(f"\nDemo baza: {DEMO_DB}")
    return report


if __name__ == "__main__":
    main()
