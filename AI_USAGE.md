# Süni intellektdən istifadə bəyanı

Tələbə: **M2026201140** · Tarix: 2026-12-13

## Nə istifadə olundu

Kodun ilkin karkası, təkrarçılığın azaldılması və sənədləşdirmə üçün **OpenCode
mühitində AI köməkçisindən** (DeepSeek V4.1 Flash) istifadə etdim. AI ilə iş
interaktiv idi: hər addımı lokaldakı real data ilə icra etdim, nəticələri yoxladım
və yalnız işləyən variantları saxladım.

## AI-ın konkret töhfəsi

| Sahə | AI-ın rolu | Mənim yoxlamam |
|---|---|---|
| `gen_w3.py` | PDF-dəki generatorun mətnini bərpa etdi | `python gen_w3.py 2026201140` ilə işə saldım; domen `kitabxana`, filiallar `Nəsimi/Binəqədi/Nərimanov` çıxdı |
| `schema.sql` | DDL karkası, PK/FK/CHECK təklifləri | Hər cədvəli və məhdudiyyəti əl ilə yoxladım; `w3/verify.py` ilə orphan FK = 0 |
| `w3/load.py`, `w3/scd2.py` | yükləmə və SCD2 məntiqi | `changes` faylını açıb versiyaları əl ilə müqayisə etdim; 6 no-op dəyişikliyi aşkar etdim |
| `queries/*.sql` | sorğuların ilk variantları | Hər sorğunu ayrı-ayrı icra etdim, nəticələri CSV ilə tutuşdurdum |
| `w3/index_experiment.py` | ölçmə skripti | 7 icra + istiləşmə ilə yenidən ölçdüm; nəticənin mənfi olduğunu qəbul etdim |
| `w3/sql_injection_demo.py` | injection nümayişi | Zəif və təhlükəsiz funksiyanı lokaldakı surət bazada işə saldım |
| `REPORT.md`, `DECISIONS.md` | mətnin ilkin redaktəsi | Rəqəmləri `artifacts/verify.json` ilə yoxladım, qərarları öz sözlərimlə yenidən yazdım |

## AI-ın istifadə etmədiyi hissələr

- **Əl ilə çəkilmiş ulduz sxemi** — kağızda özüm çəkdim (şəkil `screenshots/` altındadır).
- **Şifahi müdafiə** — bütün sorğuları və qərarları izah etməyə hazıram.
- **Data seçimi** — ID `M2026201140` və generatorun seed-i dəyişdirilməyib.

## Nəticələrin müstəqil yoxlanması

Aşağıdakı rəqəmləri AI-dan asılı olmayaraq yenidən hesabladım:

- 25 000 fakt sətri, 800 unikal oxucu, 834 SCD2 versiyası (34 real dəyişiklik).
- Ümumi gəlir **1 398 996,79 AZN**, ümumi say **62 610**.
- Ən yüksək aylıq gəlir: **2026-10 — 132 453,73 AZN**.
- Ən çox götürülən kitab: **kitab_212 — 98 hadisə, 10 304,52 AZN**.
- Filial gəliri (fakt filialı): Nəsimi 472 549,73; Nərimanov 467 861,62;
  Binəqədi 458 585,44 AZN.
- SCD2 vs SCD1 fərqi: −5 090,87 / +1 830,23 / +3 260,64 AZN.

## Vacib qeyd

Bu bəyanat dürüstdür: AI kodun və mətnin hazırlanmasını sürətləndirdi, lakin
müdafiədə tələb olunan izahat mənim məsuliyyətimdir. Əgər müəllim hər hansı sorğunu
dəyişməyi xahiş etsə, həmin sorğunu yerində izah edib yenidən yaza bilərəm.
