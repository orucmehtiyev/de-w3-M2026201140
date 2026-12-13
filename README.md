# de-w3-M2026201140 — Ulduz sxemi və analitik SQL

Həftə 3 fərdi tapşırığı. Tələbə ID: **M2026201140** (generator seed: `2026201140`).
Domen: **kitabxana** — `oxucu`, `kitab`, `götürmə`. Filiallar: **Nəsimi, Binəqədi,
Nərimanov**. Baza: **DuckDB**; yükləmə: **Python + SQLAlchemy**.

## Nə var?

- `schema.sql` — 4 ölçü (`dim_date`, `dim_branch`, `dim_book`, `dim_reader`) + 1 fakt
  (`fact_loan`), PK/FK/NOT NULL/CHECK məhdudiyyətləri ilə.
- `w3/scd2.py` — `changes` faylını SCD Type 2 kimi tətbiq edir (834 versiya).
- `queries/01–08.sql` — CTE, `DENSE_RANK` + `QUALIFY`, `LAG`, anti-join, SCD2 vs SCD1,
  indeks ölçməsi üçün point lookup.
- `w3/sql_injection_demo.py` — zəif vs parametrli sorğu (yalnız lokal surət bazada).
- `REPORT.md` — domen, sxem, yükləmə, SCD2, bütün sorğular və nəticələr.
- `DECISIONS.md` — 9 qərar, rədd edilən alternativlər və səbəblər.
- `AI_USAGE.md` — AI istifadəsinin dürüst bəyanı.

## Nəticələr (qısa)

| Göstərici | Dəyər |
|---|---:|
| `fact_loan` | 25 000 sətir |
| `dim_reader` | 834 versiya (800 oxucu) |
| `dim_date` | 332 gün (2026-01-01 → 2026-11-28) |
| Ümumi gəlir | 1 398 996,79 AZN |
| Ən yüksək ay | 2026-10 — 132 453,73 AZN |
| Ən çox götürülən kitab | kitab_212 — 10 304,52 AZN |
| İstifadə olunmamış kitab | 0 |

SCD2 vs SCD1 filial gəliri fərqi: Binəqədi **−5 090,87**, Nərimanov **+1 830,23**,
Nəsimi **+3 260,64** AZN (cəm sıfırdır — yalnız bölgü dəyişir).

## İşə salma

```powershell
python -m pip install -r requirements.txt
python gen_w3.py 2026201140
python run_all.py
python -m tools.capture
```

`run_all.py` sıra ilə: DDL + yükləmə → bütün sorğular → bütövlük yoxlaması →
indeks ölçməsi → SQL injection nümayişi. Nəticələr `artifacts/` altında yazılır.

## Vacib qeyd

Tapşırığın 3-cü bəndi üçün ulduz sxemi **kağızda əl ilə** çəkilməli və küncündə
**ad, ID, tarix** əl yazısı ilə olmalıdır. Həmin fotoşəkil
`screenshots/sxem_el_ile.jpg` kimi repoya əlavə edilməlidir.
`screenshots/00_ulduz_sxemi.png` yalnız rəqəmsal köməkçi diaqramdır.

Xam CSV-lər və `*.duckdb` repoya yüklənmir; onlar generator və kodla tam bərpa olunur.
