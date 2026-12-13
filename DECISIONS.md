# Qərar jurnalı — Həftə 3

Tələbə: **M2026201140** · Domen: **kitabxana** (`oxucu`, `kitab`, `götürmə`) ·
Filiallar: **Nəsimi, Binəqədi, Nərimanov** · Tarix: 2026-12-13

Aşağıdakı qərarların hər biri üçün rədd edilən alternativ və səbəb göstərilir.

---

## Q1. Fakt cədvəlinin dənəvərliyi — bir sətir = bir götürmə hadisəsi

**Qərar.** `fact_loan` cədvəlində hər sətir OLTP-dəki bir `event_id`-yə uyğundur:
bir oxucu bir kitabı bir filialda bir tarixdə götürür. `quantity` həmin hadisədəki
nüsxə sayıdır, `revenue = dim_book.price × quantity`.

**Rədd edilən alternativ.** Gündəlik aqreqasiya (bir oxucu + bir kitab + bir gün = bir sətir).

**Səbəb.** Aqreqasiya `event_id`-ni və hadisə səviyyəsindəki filialı itirir; SCD2 ilə
tarixi filialı düzgün bağlamaq üçün hər hadisənin öz tarixi lazımdır. Bundan əlavə,
top-3 kitab və indeks ölçmələri kimi sorğular hadisə səviyyəsində daha dəqiqdir.
25 000 sətir bu həcm üçün tamamilə məqbuldur.

---

## Q2. Surroqat açarlar — `*_key` sütunları

**Qərar.** Bütün ölçülərdə süni tam ədəd açar (`reader_key`, `book_key`, `branch_key`,
`date_key`) istifadə olunur; təbii açarlar (`reader_id`, `book_id`, `event_id`) ayrıca
saxlanılır.

**Rədd edilən alternativ.** Təbii açarları birbaşa PK/FK kimi istifadə etmək.

**Səbəb.** SCD2-də bir `reader_id`-nin bir neçə versiyası olur; `reader_id` unikal
olmadığı üçün PK ola bilməz. Surroqat açar versiyaları bir-birindən ayırır, fakt
cədvəlini kiçik tam ədədlərlə saxlayır və mənbə sistemin açarı dəyişdikdə tarixi
əlaqələri qoruyur. `event_id` faktda `UNIQUE` degenerate açar kimi qalır ki, yükləmə
təkrarını tutmaq mümkün olsun.

---

## Q3. Şəxs ölçüsündə SCD Type 2 (SCD1 deyil)

**Qərar.** `dim_reader` üçün SCD Type 2: `valid_from`, `valid_to`, `is_current`.
`changes` faylındakı hər real dəyişiklik köhnə versiyanı `changed_at − 1 gün` ilə
bağlayır və yeni versiya açır. Cari versiyada `valid_to = NULL`, `is_current = TRUE`.

**Rədd edilən alternativ.** SCD Type 1 — dəyəri yerində yeniləmək.

**Səbəb.** SCD1 keçmişi itirir: oxucu filialını dəyişdikdən sonra bütün köhnə
götürmələr yeni filiala aid edilir və filial gəliri təhrif olunur. SCD2 ilə hər fakt
öz tarixində qüvvədə olan versiyaya qoşulur. Nəticə (bax `queries/05_scd1_vs_scd2.sql`):
Binəqədi SCD2-də 5 090,87 AZN **az**, Nəsimi 3 260,64 AZN **çox** görünür — bu,
məhz tarixi atributun düzgün saxlanmasının effektidir. Rəhbər üçün düzgün hesabat
SCD2-dir; SCD1 yalnız "hazırda hansı filiala bağlıdır" sualına cavab verir.

---

## Q4. No-op dəyişikliklər versiyalaşdırılmır

**Qərar.** `changes` sətrində yeni filial və plan cari vəziyyətlə eynidirsə, yeni
versiya açılmır.

**Rədd edilən alternativ.** Hər `changes` sətri üçün kor-koranə versiya yaratmaq.

**Səbəb.** 40 dəyişiklik sətrinin 6-sı heç nəyi dəyişmir (təsadüfi generator eyni
filial/plan seçib). Belə sətirlər üçün versiya yaratmaq eyni atributlu iki versiya
yəni mənasız tarixçə yaradır. Nəticədə 800 ilkin + 34 real dəyişiklik = **834**
versiya alınır; `w3/verify.py` no-op versiyaların sayını **0** yoxlayır.

---

## Q5. Top-3 üçün `DENSE_RANK`, `RANK` deyil

**Qərar.** `queries/02_top3_items.sql` hər ay üzrə `DENSE_RANK() OVER (PARTITION BY
year, month ORDER BY revenue DESC)` istifadə edir və DuckDB-nin `QUALIFY` bəndi ilə
`rnk <= 3` filtrləyir.

**Rədd edilən alternativ.** `RANK()`.

**Səbəb.** `RANK` bərabər gəlirlərdə boşluq yaradır (1, 1, 3). Belə halda "top-3"
sorğusu yalnız 2 fərqli elementi qaytara bilər. `DENSE_RANK` bərabərləri eyni yerdə
saxlayır və növbəti elementi 2-ci yerə keçirir; bizə "ən yaxşı 3 fərqli element"
lazım olduğu üçün bu daha uyğundur. `QUALIFY` alt sorğunu aradan qaldırır və planı
sadələşdirir.

---

## Q6. İstifadə olunmamış elementlər üçün `NOT EXISTS`

**Qərar.** `queries/04_unused_items.sql` anti-join kimi `NOT EXISTS` istifadə edir.

**Rədd edilən alternativ.** `LEFT JOIN fact_loan ... WHERE f.book_key IS NULL`.

**Səbəb.** Hər iki variant eyni semantikanı verir, lakin `NOT EXISTS` optimallaşdırıcıya
semi-join kimi erkən çıxış imkanı verir və `NULL` davranışı ilə bağlı tələ yaratmır.
Nəticə: 300 kitabın hamısı ən azı bir dəfə götürüldüyü üçün sorğu **0 sətir**
qaytarır; bu, məlumatın düzgünlüyünü təsdiqləyən gözlənilən nəticədir.

---

## Q7. Faktda filial — hadisənin filialı; ölçüdə filial — oxucunun filialı

**Qərar.** `fact_loan.branch_key` götürmənin baş verdiyi filialdır (OLTP `events.branch`).
`dim_reader.branch_key` isə oxucunun həmin tarixdə qeydiyyatda olduğu filialdır (SCD2).

**Rədd edilən alternativ.** Faktda yalnız oxucunun filialını saxlamaq.

**Səbəb.** İki fərqli biznes sualı var: "hansı filialda neçə götürmə oldu?" (fakt filialı)
və "oxucu hansı filiala aid idi?" (SCD2). İkisini qarışdırmaq filial gəlirini yanlış
bölgüyə gətirir. `05_scd1_vs_scd2.sql` məhz bu fərqi ölçür.

---

## Q8. DuckDB + SQLAlchemy, PostgreSQL əvəzinə

**Qərar.** Baza `warehouse.duckdb` faylıdır; yükləmə Python + SQLAlchemy ilə, sorğular
`text()` + bind parametrləri ilə icra olunur.

**Rədd edilən alternativ.** PostgreSQL serveri qurmaq.

**Səbəb.** Tapşırıq DuckDB-yə icazə verir; DuckDB tək faylda işləyir, quraşdırma və
server idarəetməsi tələb etmir, analitik aqreqasiyalarda sürətlidir. SQLAlchemy
`duckdb-engine` vasitəsilə eyni parametrli API-ni verir, yəni kod PostgreSQL-ə keçəndə
dəyişməz. İndeks təcrübəsi (5f) DuckDB-nin sütun əsaslı skanının 25 000 sətirdə
üstün olduğunu göstərdi; bu, qərarı əsaslandıran əlavə faktdır.

---

## Q9. `dim_date` data aralığına görə qurulur

**Qərar.** `dim_date` 2026-01-01 — 2026-11-28 aralığını əhatə edir (332 gün), yəni
faktdakı minimum və maksimum tarix.

**Rədd edilən alternativ.** Sabit 10 illik təqvim (3653 gün) yaratmaq.

**Səbəb.** Tapşırıq "data aralığınıza görə doldurun" deyir. Yalnız istifadə olunan
aralığı saxlamaq ölçünü kiçik və mənalı edir; boş tarixlər faktla əlaqəsiz qalıb
hesabatı şişirtmir. Gələcəkdə data artarsa, `w3/load.py` aralığı avtomatik genişləndirir.
