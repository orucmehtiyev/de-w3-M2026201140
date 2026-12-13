# Həftə 3 — Ulduz sxemi və analitik SQL

**Tələbə ID:** M2026201140 · **Domen:** kitabxana (`oxucu`, `kitab`, `götürmə`) ·
**Filiallar:** Nəsimi, Binəqədi, Nərimanov · **Baza:** DuckDB · **Tarix:** 2026-12-13

Repo: `de-w3-M2026201140`

---

## 0. Qısa xülasə

| Göstərici | Dəyər |
|---|---:|
| Xam `people` sətirləri | 800 |
| Xam `items` sətirləri | 300 |
| Xam `events` sətirləri | 25 000 |
| Xam `changes` sətirləri | 40 |
| `dim_reader` versiyaları | 834 (800 ilkin + 34 real dəyişiklik) |
| `fact_loan` sətirləri | 25 000 |
| Ümumi gəlir | **1 398 996,79 AZN** |
| Ümumi götürülən nüsxə | 62 610 |
| Ən yüksək aylıq gəlir | 2026-10 — 132 453,73 AZN |
| Ən çox götürülən kitab | kitab_212 — 98 hadisə, 10 304,52 AZN |
| İstifadə olunmamış kitab | 0 |

---

## 1. Domenin təhlili

Generator `python gen_w3.py 2026201140` ilə işə salındı və domen **kitabxana** oldu:
şəxs = `oxucu`, element = `kitab`, hadisə = `götürmə`. Üç filial var: **Nəsimi,
Binəqədi, Nərimanov**. Biznes prosesi belədir: oxucu filialda kitab götürür, hər
götürmədə nüsxə sayı (`quantity`) qeyd olunur; kitabın qiyməti ilə nüsxə sayının hasili
götürmənin gəlirini verir. Oxucunun filialı və planı (`standart`/`premium`) zamanla
dəyişə bilər; bu dəyişikliklər `changes` faylında ayrıca saxlanılır. Buna görə şəxs
ölçüsü tarixi versiyalarla (SCD2) saxlanmalıdır ki, keçmiş götürmələr düzgün filiala
aid edilsin.

**Dənəvərlik (bir cümlə):** `fact_loan`-da **bir sətir = bir götürmə hadisəsi**
(bir oxucunun bir kitabı bir filialda bir tarixdə götürməsi, `event_id` ilə unikal).

---

## 2. Ulduz sxemi

### 2.1. Sxem (Mermaid)

```mermaid
erDiagram
    dim_date {
        INTEGER date_key PK
        DATE full_date
        INTEGER year
        INTEGER month
        INTEGER day
        INTEGER quarter
        VARCHAR month_name
        INTEGER weekday
        BOOLEAN is_weekend
    }
    dim_branch {
        INTEGER branch_key PK
        VARCHAR branch_name
    }
    dim_book {
        INTEGER book_key PK
        INTEGER book_id
        VARCHAR title
        VARCHAR category
        DECIMAL price
    }
    dim_reader {
        INTEGER reader_key PK
        INTEGER reader_id
        VARCHAR name
        INTEGER branch_key FK
        VARCHAR plan
        DATE valid_from
        DATE valid_to
        BOOLEAN is_current
    }
    fact_loan {
        BIGINT loan_key PK
        INTEGER event_id
        INTEGER reader_key FK
        INTEGER book_key FK
        INTEGER branch_key FK
        INTEGER date_key FK
        INTEGER quantity
        DECIMAL revenue
    }
    dim_branch ||--o{ dim_reader : "oxucunun filialı"
    dim_branch ||--o{ fact_loan : "hadisənin filialı"
    dim_book   ||--o{ fact_loan : "götürülən kitab"
    dim_reader ||--o{ fact_loan : "götürməni edən oxucu"
    dim_date   ||--o{ fact_loan : "götürmə tarixi"
```

Rəqəmsal diaqram: `screenshots/00_ulduz_sxemi.png`. Mermaid mətni: `schema.mmd`.

### 2.2. DDL xüsusiyyətləri (`schema.sql`)

- **4 ölçü** (`dim_date`, `dim_branch`, `dim_book`, `dim_reader`) + **1 fakt** (`fact_loan`).
- Hər cədvəldə **PRIMARY KEY**; faktda dörd **FOREIGN KEY**.
- `NOT NULL` bütün vacib sütunlarda.
- **CHECK** məhdudiyyətləri: `quantity BETWEEN 1 AND 4`, `revenue >= 0`,
  `category IN ('A','B','C','D')`, `plan IN ('standart','premium')`,
  `valid_to IS NULL OR valid_to >= valid_from`, `year/month/quarter` aralıqları.
- `dim_reader` üçün `UNIQUE (reader_id, valid_from)` — eyni oxucunun eyni gündə iki
  versiyası ola bilməz.
- `fact_loan.event_id` **UNIQUE** — OLTP təbii açarı təkrar yükləməni tutur.
- `fact_loan.branch_key` = götürmənin baş verdiyi filial; `dim_reader.branch_key` =
  oxucunun həmin tarixdəki filialı. Bu iki anlayış qəsdən ayrıdır (bax Q7).

> **Vacib:** Tapşırığın 3-cü bəndi üçün ulduz sxemi **kağızda əl ilə** çəkilməli,
> küncündə **ad, ID və tarix əl yazısı** ilə olmalıdır. Bu fotoşəkil
> `screenshots/sxem_el_ile.jpg` kimi repoya əlavə edilməlidir. `00_ulduz_sxemi.png`
> yalnız rəqəmsal köməkçi diaqramdır və əl ilə çəkilişi əvəz etmir.

---

## 3. Yükləmə

Yükləmə `w3/load.py` ilə aparılır: əvvəlcə `schema.sql` DDL-i icra olunur, sonra
ölçülər və fakt yazılır. Yazmalar **SQLAlchemy** `to_sql` ilə, oxumalar `text()` +
**bind parametrləri** ilə gedir. `dim_date` faktın minimum və maksimum tarixinə görə
doldurulur (2026-01-01 → 2026-11-28).

| Cədvəl | Sətir sayı |
|---|---:|
| `dim_date` | 332 |
| `dim_branch` | 3 |
| `dim_book` | 300 |
| `dim_reader` | 834 |
| `fact_loan` | 25 000 |

Bütövlük yoxlaması (`w3/verify.py`):

- FK orphan sayı: **0**
- Cari versiyalar: **800** (hər oxucu üçün bir `is_current = TRUE`)
- Maksimum versiya sayı: **3**
- No-op versiya sayı: **0**
- Tarixi olmayan fakt: **0**

---

## 4. SCD Type 2

`changes` faylındakı hər sətir bir atribut dəyişikliyidir (filial və/və ya plan).
`w3/scd2.py` hər real dəyişiklik üçün:

1. köhnə versiyanı `valid_to = changed_at − 1 gün` ilə bağlayır;
2. `valid_from = changed_at` olan yeni versiya açır;
3. cari versiyada `valid_to = NULL`, `is_current = TRUE` saxlayır.

**No-op qərarı:** 40 dəyişiklik sətrinin 6-sı cari filial/planı təkrarlayır. Belə
sətirlər üçün versiya açılmır (Q4). Nəticə: 800 + 34 = **834 versiya**.

### Ən çox dəyişən şəxslər (`queries/07_most_changed_versions.sql`)

| reader_id | name | branch | plan | valid_from | valid_to | is_current | versiya |
|---:|---|---|---|---|---|---|---:|
| 22 | oxucu_22 | Nəsimi | premium | 2026-01-01 | 2026-07-31 | FALSE | 3 |
| 22 | oxucu_22 | Nərimanov | premium | 2026-08-01 | 2026-09-30 | FALSE | 3 |
| 22 | oxucu_22 | Nəsimi | premium | 2026-10-01 | NULL | TRUE | 3 |
| 577 | oxucu_577 | Nərimanov | standart | 2026-01-01 | 2026-05-31 | FALSE | 3 |
| 577 | oxucu_577 | Nəsimi | premium | 2026-06-01 | 2026-09-30 | FALSE | 3 |
| 577 | oxucu_577 | Binəqədi | premium | 2026-10-01 | NULL | TRUE | 3 |

Qeyd: 412-ci oxucunun iki dəyişikliyindən biri no-opdur (2026-09-01-də artıq
Nərimanov/standart idi), buna görə onun 2 versiyası var. Sorğu `RANK()` ilə ən yüksək
versiya sayını tapır və bərabərlik olduqda hər iki lideri göstərir.

---

## 5. Analitik sorğular

Bütün SQL faylları `queries/` altındadır; nəticələr `artifacts/results/*.csv`-dədir.
Hər sorğu `w3/run_queries.py` tərəfindən **parametrli** icra olunur.

### (a) Filial üzrə aylıq hadisə sayı və gəlir — CTE

<details>
<summary><code>queries/01_branch_monthly.sql</code></summary>

```sql
WITH monthly AS (
    SELECT
        b.branch_name,
        d.year,
        d.month,
        COUNT(*)            AS events,
        SUM(f.quantity)     AS items,
        SUM(f.revenue)      AS revenue
    FROM fact_loan f
    JOIN dim_date   d ON d.date_key = f.date_key
    JOIN dim_branch b ON b.branch_key = f.branch_key
    WHERE d.full_date >= CAST(:start_date AS DATE)
      AND d.full_date <= CAST(:end_date   AS DATE)
    GROUP BY b.branch_name, d.year, d.month
)
SELECT
    branch_name,
    printf('%04d-%02d', year, month) AS month,
    events,
    items,
    ROUND(revenue, 2) AS revenue
FROM monthly
ORDER BY branch_name, year, month;
```

</details>

İlk sətirlər (33 sətir):

| branch_name | month | events | items | revenue |
|---|---|---:|---:|---:|
| Binəqədi | 2026-01 | 811 | 2093 | 46 320,60 |
| Binəqədi | 2026-02 | 727 | 1827 | 40 947,61 |
| Binəqədi | 2026-03 | 707 | 1696 | 37 943,27 |
| Binəqədi | 2026-04 | 734 | 1880 | 40 864,23 |
| Binəqədi | 2026-05 | 754 | 1912 | 42 256,51 |
| Binəqədi | 2026-06 | 691 | 1771 | 39 076,80 |

### (b) Hər ayın top-3 elementi — DENSE_RANK + QUALIFY

<details>
<summary><code>queries/02_top3_items.sql</code></summary>

```sql
WITH item_month AS (
    SELECT
        d.year, d.month, i.book_key, i.title,
        SUM(f.revenue)  AS revenue,
        SUM(f.quantity) AS items
    FROM fact_loan f
    JOIN dim_date d ON d.date_key = f.date_key
    JOIN dim_book i ON i.book_key = f.book_key
    WHERE d.year = :year
    GROUP BY d.year, d.month, i.book_key, i.title
)
SELECT
    year, month,
    DENSE_RANK() OVER (PARTITION BY year, month ORDER BY revenue DESC) AS rnk,
    title,
    ROUND(revenue, 2) AS revenue,
    items
FROM item_month
QUALIFY rnk <= 3
ORDER BY year, month, rnk, title;
```

</details>

**Nə üçün `DENSE_RANK`, `RANK` deyil?** `RANK` bərabər gəlirlərdə boşluq yaradır
(1, 1, 3); bu halda "top-3" yalnız 2 fərqli element qaytara bilər. `DENSE_RANK`
bərabərləri eyni yerdə saxlayır və növbəti elementi 2-ci yerə keçirir — bizə "ən yaxşı
3 fərqli element" lazımdır.

İlk sətirlər (33 sətir = 11 ay × 3):

| year | month | rnk | title | revenue | items |
|---:|---:|---:|---|---:|---:|
| 2026 | 1 | 1 | kitab_64 | 1 638,90 | 45 |
| 2026 | 1 | 2 | kitab_94 | 1 276,56 | 36 |
| 2026 | 1 | 3 | kitab_249 | 1 212,44 | 34 |
| 2026 | 2 | 1 | kitab_204 | 1 589,28 | 44 |
| 2026 | 2 | 2 | kitab_242 | 1 484,42 | 46 |
| 2026 | 2 | 3 | kitab_299 | 1 478,00 | 50 |

### (c) Filial üzrə aylıq artım faizi — LAG

<details>
<summary><code>queries/03_branch_growth.sql</code></summary>

```sql
WITH monthly AS (
    SELECT b.branch_name, d.year, d.month, SUM(f.revenue) AS revenue
    FROM fact_loan f
    JOIN dim_date   d ON d.date_key = f.date_key
    JOIN dim_branch b ON b.branch_key = f.branch_key
    WHERE d.full_date >= CAST(:start_date AS DATE)
      AND d.full_date <= CAST(:end_date   AS DATE)
    GROUP BY b.branch_name, d.year, d.month
),
with_prev AS (
    SELECT *,
           LAG(revenue) OVER (PARTITION BY branch_name ORDER BY year, month) AS prev_revenue
    FROM monthly
)
SELECT
    branch_name,
    printf('%04d-%02d', year, month) AS month,
    ROUND(revenue, 2) AS revenue,
    ROUND(prev_revenue, 2) AS prev_revenue,
    ROUND(100.0 * (revenue - prev_revenue) / prev_revenue, 2) AS growth_pct
FROM with_prev
ORDER BY branch_name, year, month;
```

</details>

İlk sətirlər (33 sətir):

| branch_name | month | revenue | prev_revenue | growth_pct |
|---|---|---:|---:|---:|
| Binəqədi | 2026-01 | 46 320,60 | NULL | NULL |
| Binəqədi | 2026-02 | 40 947,61 | 46 320,60 | −11,60 |
| Binəqədi | 2026-03 | 37 943,27 | 40 947,61 | −7,34 |
| Binəqədi | 2026-04 | 40 864,23 | 37 943,27 | 7,70 |
| Binəqədi | 2026-05 | 42 256,51 | 40 864,23 | 3,41 |
| Binəqədi | 2026-06 | 39 076,80 | 42 256,51 | −7,52 |

Birinci ay üçün `prev_revenue` və `growth_pct` qəsdən `NULL`-dur: əvvəlki ay yoxdur.

### (d) Heç vaxt istifadə olunmamış elementlər — anti-join

<details>
<summary><code>queries/04_unused_items.sql</code></summary>

```sql
SELECT i.book_id, i.title, i.category, i.price
FROM dim_book i
WHERE NOT EXISTS (
    SELECT 1
    FROM fact_loan f
    WHERE f.book_key = i.book_key
)
ORDER BY i.book_id;
```

</details>

Nəticə: **0 sətir**. 300 kitabın hamısı ən azı bir dəfə götürülüb. Bu, sorğunun
səhv olduğunu deyil, data paylanmasının belə olduğunu göstərir; `w3/verify.py`
`unused_books = 0` ilə təsdiqləyir. `NOT EXISTS` semi-join kimi optimallaşdırılır və
`LEFT JOIN ... IS NULL` ilə eyni semantikanı `NULL` tələsi olmadan verir.

### (e) Filial gəliri: SCD2 vs SCD1

<details>
<summary><code>queries/05_scd1_vs_scd2.sql</code></summary>

```sql
WITH scd2 AS (
    SELECT b.branch_name,
           SUM(f.revenue) AS revenue_scd2,
           COUNT(*)       AS events_scd2
    FROM fact_loan f
    JOIN dim_reader r ON r.reader_key = f.reader_key
    JOIN dim_branch b ON b.branch_key = r.branch_key
    GROUP BY b.branch_name
),
scd1 AS (
    SELECT b.branch_name,
           SUM(f.revenue) AS revenue_scd1,
           COUNT(*)       AS events_scd1
    FROM fact_loan f
    JOIN dim_reader r ON r.reader_key = f.reader_key
    JOIN dim_reader c ON c.reader_id = r.reader_id AND c.is_current
    JOIN dim_branch b ON b.branch_key = c.branch_key
    GROUP BY b.branch_name
)
SELECT
    s2.branch_name,
    s2.events_scd2,
    ROUND(s2.revenue_scd2, 2) AS revenue_scd2,
    ROUND(s1.revenue_scd1, 2) AS revenue_scd1,
    ROUND(s2.revenue_scd2 - s1.revenue_scd1, 2) AS diff_scd2_minus_scd1
FROM scd2 s2
JOIN scd1 s1 ON s1.branch_name = s2.branch_name
ORDER BY s2.branch_name;
```

</details>

| branch_name | events (SCD2) | revenue SCD2 | revenue SCD1 | fərq (SCD2 − SCD1) |
|---|---:|---:|---:|---:|
| Binəqədi | 8 148 | 455 025,05 | 460 115,92 | **−5 090,87** |
| Nərimanov | 8 492 | 478 713,47 | 476 883,24 | **+1 830,23** |
| Nəsimi | 8 360 | 465 258,27 | 461 997,63 | **+3 260,64** |

**İzah.** SCD2 hər götürməni oxucunun **həmin tarixdəki** filialına aid edir; SCD1
isə bütün keçmiş götürmələri oxucunun **cari** filialına köçürür. Fərqlərin cəmi sıfırdır
(−5 090,87 + 1 830,23 + 3 260,64 = 0), yəni ümumi gəlir dəyişmir, yalnız filiallar arasında
bölgü dəyişir. Tarixi gəlir hesabatı üçün düzgün variant **SCD2**-dir; SCD1 yalnız
"hazırda hansı filialın müştərisidir" sualı üçün mənalıdır.

### (f) Ən yavaş sorğu üçün indeksdən əvvəl/sonra EXPLAIN ANALYZE

Ən yavaş sorğu `01_branch_monthly.sql`-dir (bütün fakt üzrə filial × ay aqreqasiyası).
Ölçmə `w3/index_experiment.py` ilə aparılır: hər vəziyyətdə **1 istiləşmə + 15 icra**;
cədvəldə ən yaxşı (minimum) vaxt verilib, median da faylda saxlanılır. Yaradılan indekslər:

```sql
CREATE INDEX idx_fact_reader       ON fact_loan(reader_key);
CREATE INDEX idx_fact_date         ON fact_loan(date_key);
CREATE INDEX idx_fact_branch_date  ON fact_loan(branch_key, date_key);
CREATE INDEX idx_dim_date_full     ON dim_date(full_date);
```

| Sorğu | Əvvəl (aralıq) | Sonra (aralıq) | Nəticə | Plan dəyişdi? | Fakt skanı |
|---|---:|---:|---|---|---|
| `01_branch_monthly.sql` (ən yavaş) | 9–25 ms | 8–25 ms | qazanc yox | Xeyr | `SEQ_SCAN` → `SEQ_SCAN` |
| `06_branch_month_detail.sql` (seleptiv) | 4–11 ms | 5–11 ms | qazanc yox | Xeyr | `SEQ_SCAN` → `SEQ_SCAN` |
| `08_reader_loans.sql` (point lookup) | 5–14 ms | 5–13 ms | qazanc yox | Xeyr | `SEQ_SCAN` → `SEQ_SCAN` |

Aralıqlar bir neçə ayrı ölçmə run-undan götürülüb; dəqiq son run
`artifacts/index_timings.json`-dədir. 25 000 sətir çox kiçik olduğu üçün millisaniyə
ölçmələri CPU tezliyi və cache effektlərinə həssasdır.

**Nəticə və izah.** DuckDB 2.0.1-də 25 000 sətirlik fakt üçün optimallaşdırıcı hər üç
sorğuda **Sequential Scan** seçir; indekslər plan strukturunu dəyişmir. Median vaxtlar
run-dan run-a kəskin dəyişir: bəzi ölçmələrdə 1,4× "sürət", bəzilərində 0,7× "yavaşlama"
alınır — işarəsi belə dəyişdiyi üçün bunu real qazanc kimi qəbul etmək olmaz. Səbəb:
25 000 sətir çox kiçikdir, ölçmə CPU tezliyi və cache effektlərinə həssasdır. Cədvəldə
buna görə aralıq verilib və heç bir ciddi sürət qazancı iddia edilmir. DuckDB sütun
əsaslı saxlayır, zonaxəritələri və dinamik filtrlər tətbiq edir; bu həcmdə tam skan
indeks gedişindən ucuzdur. Planda görünən `Index Scan` sətirləri kiçik ölçülərə
(`dim_branch` PK, `dim_date` UNIQUE) aiddir, fakt cədvəlinə yox. Buna görə istehsalatda
bu iş yükü üçün əlavə indeks tövsiyə etmirəm: onlar yazma və disk xərcini artırır,
oxuma qazancı vermir. Tələb olunan ölçmə yenə də tam aparılıb və planlar saxlanılıb:

- `artifacts/explain_slowest_before.txt` / `..._after.txt`
- `artifacts/explain_selective_before.txt` / `..._after.txt`
- `artifacts/explain_point_lookup_before.txt` / `..._after.txt`
- xam nəticələr: `artifacts/index_timings.json`

> Qeyd: vaxt ölçmələri qeyri-deterministikdir (CPU, cache, OS). SQL nəticələri isə
> deterministikdir və hər icrada eynidir.

---

## 6. SQL injection nümayişi

`w3/sql_injection_demo.py` yalnız **lokal surət** bazada (`artifacts/injection_demo.duckdb`)
işləyir. Zəif funksiya filial adını birbaşa SQL sətrinə birləşdirir:

```python
sql = SQL_TEMPLATE.format(branch=branch)
```

Düzgün funksiya isə sabit SQL + bind parametri istifadə edir:

```python
con.execute(SQL_SAFE, [branch])
```

| Addım | Giriş | Nəticə |
|---|---|---:|
| Zəif kod, normal | `Nəsimi` | 1 sətir |
| Zəif kod, injection | `Nəsimi' OR '1'='1` | **3 sətir — bütün filiallar** |
| Təhlükəsiz kod, normal | `Nəsimi` | 1 sətir |
| Təhlükəsiz kod, injection | `Nəsimi' OR '1'='1` | **0 sətir** |

İnjectiondan sonra cədvəl sayları dəyişməyib: `dim_book=300`, `dim_branch=3`,
`dim_date=332`, `dim_reader=834`, `fact_loan=25000`. Yəni zəif kod yalnız məlumatı
sızdırdı, bazanı silmədi; parametrli variant isə girişi sadəcə "belə filial yoxdur"
kimi qiymətləndirdi. Tam çıxış: `artifacts/sql_injection_demo.txt`.

---

## 7. Əlavə sorğular

- `queries/06_branch_month_detail.sql` — bir filial + bir ay drill-down (Nəsimi, 2026-08:
  768 hadisə, 1 953 nüsxə, 44 338,30 AZN).
- `queries/07_most_changed_versions.sql` — ən çox dəyişən oxucuların bütün versiyaları.
- `queries/08_reader_loans.sql` — bir oxucunun (reader_id = 22) bütün götürmələri; 24 sətir.

---

## 8. Maraqlı məsləhətlərdən sınaq

1. **Sxemi kodla çəkmək (Mermaid).** `schema.mmd` faylında `erDiagram` yazdım; GitHub
   onu avtomatik render edir. Öyrəndim ki, sxemi mətn kimi saxlamaq diff-i və review-u
   asanlaşdırır, şəkil faylı isə tez köhnəlir.
2. **DuckDB `QUALIFY`.** `02_top3_items.sql`-də pəncərə funksiyasının nəticəsini alt
   sorğusuz filtrlədim. Öyrəndim ki, `QUALIFY` SQL-i qısaldır və planı sadələşdirir,
   amma `WHERE` ilə eyni vaxtda istifadə edildikdə icra sırasını yadda saxlamaq lazımdır:
   `WHERE` aqreqasiyadan əvvəl, `QUALIFY` pəncərə funksiyasından sonra işləyir.

Əlavə olaraq `duckdb_settings()` vasitəsilə `index_scan_max_count` və
`index_scan_percentage` parametrlərini araşdırdım; (f) bəndindəki mənfi nəticənin
səbəbini anlamağa kömək etdi.

---

## 9. Reproduksiya

```powershell
# 1) asılılıqlar
python -m pip install -r requirements.txt

# 2) fərdi data (ID-nin yalnız rəqəm hissəsi)
python gen_w3.py 2026201140

# 3) hər şeyi sıfırdan qur və işlət
python run_all.py

# 4) ekran görüntüləri (whoami + date + ID başlıqlı)
python -m tools.capture
```

`run_all.py` ardıcıllığı: `w3.load` → `w3.run_queries` → `w3.verify` →
`w3.index_experiment` → `w3.sql_injection_demo`. Xam CSV-lər və `*.duckdb` repoya
yüklənmir (`.gitignore`); onlar generator və kodla bərpa olunur.

---

## 10. Fayl strukturu

```
de-w3-M2026201140/
├── gen_w3.py                 # PDF-dən bərpa olunmuş generator
├── schema.sql                # DDL: 4 ölçü + 1 fakt
├── schema.mmd                # Mermaid erDiagram
├── run_all.py                # bütün addımlar
├── w3/
│   ├── config.py             # ID, domen, yollar, parametrlər
│   ├── scd2.py               # SCD2 versiyalaşdırma + validasiya
│   ├── load.py               # DDL + ölçülər + fakt (SQLAlchemy)
│   ├── run_queries.py        # bütün SQL faylları, parametrli
│   ├── index_experiment.py   # (f) EXPLAIN ANALYZE ölçməsi
│   ├── sql_injection_demo.py # tapşırıq 6
│   └── verify.py             # bütövlük yoxlamaları
├── queries/                  # 01–08 ayrı .sql faylları
├── artifacts/                # row_counts, verify, timings, planlar, nəticələr
├── screenshots/              # PNG + TXT (whoami/date/ID başlıqlı)
├── tools/                    # capture, profil, sxem, diaqram
├── REPORT.md
├── DECISIONS.md
├── AI_USAGE.md
└── requirements.txt
```

---

## 11. Ekran görüntüləri

| Fayl | Məzmun |
|---|---|
| `screenshots/00_ulduz_sxemi.png` | Rəqəmsal ulduz sxemi diaqramı |
| `screenshots/01_domen.png` | Domen, filiallar, xam data profili |
| `screenshots/02_ddl.png` | `schema.sql` DDL |
| `screenshots/03_yukleme.png` | Yükləmə + sətir sayları + bütövlük |
| `screenshots/04_scd2.png` | SCD2 versiyaları |
| `screenshots/05_sorgular.png` | Analitik sorğuların nəticələri |
| `screenshots/06_indeks.png` | İndeks ölçməsi |
| `screenshots/07_injection.png` | SQL injection nümayişi |
| `screenshots/08_git.png` | Git commit tarixçəsi |
| `screenshots/sxem_el_ile.jpg` | **Əl ilə çəkilmiş sxem — tələbə əlavə etməlidir** |

---

## 12. Məhdudiyyətlər

- **Əl ilə çəkilmiş sxem** hələlik yoxdur; yuxarıdakı qeydə bax.
- Vaxt ölçmələri maşın yükündən asılıdır; median və minimum birlikdə verilib.
- Xam data repoda saxlanmır; müəllim eyni ID ilə generatoru işlədib rəqəmləri
  təkrar yoxlaya bilər.
