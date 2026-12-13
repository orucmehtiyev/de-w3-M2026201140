"""Ulduz sxeminin avtomatik diaqramı (əl ilə çəkilmiş şəklin əvəzi DEYİL).

`python -m tools.draw_schema` → `screenshots/00_ulduz_sxemi.png`.
Tapşırıq 3 ayrıca kağızda əl ilə çəkilməlidir; bu fayl yalnız rəqəmsal köməkçidir.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screenshots" / "00_ulduz_sxemi.png"
WIDTH, HEIGHT = 1700, 1050
BG = (250, 250, 252)
BOX = (255, 255, 255)
BORDER = (40, 70, 120)
TEXT = (25, 30, 40)
MUTED = (90, 100, 120)
ACCENT = (200, 60, 60)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "consolab.ttf" if bold else "consola.ttf"
    path = Path("C:/Windows/Fonts") / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def draw_table(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    width: int,
    title: str,
    fields: list[str],
    color: tuple[int, int, int] = BORDER,
) -> tuple[int, int, int, int]:
    header_h = 40
    line_h = 27
    height = header_h + line_h * len(fields) + 14
    draw.rounded_rectangle([x, y, x + width, y + height], radius=10, fill=BOX, outline=color, width=3)
    draw.rounded_rectangle([x, y, x + width, y + header_h], radius=10, fill=color)
    draw.rectangle([x, y + header_h - 10, x + width, y + header_h], fill=color)
    draw.text((x + 16, y + 8), title, font=font(22, True), fill=(255, 255, 255))
    for index, field in enumerate(fields):
        draw.text((x + 18, y + header_h + 8 + index * line_h), field, font=font(17), fill=TEXT)
    return x, y, x + width, y + height


def connect(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    label: str,
    label_offset: tuple[int, int] = (0, 0),
) -> None:
    draw.line([start, end], fill=ACCENT, width=3)
    mx = (start[0] + end[0]) // 2 + label_offset[0]
    my = (start[1] + end[1]) // 2 + label_offset[1]
    draw.text((mx, my), label, font=font(15), fill=ACCENT)


def main() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)

    draw.text((40, 28), "Ulduz sxemi — kitabxana domeni", font=font(34, True), fill=TEXT)
    draw.text(
        (40, 78),
        f"M2026201140 · 2026201140 · {dt.date.today():%Y-%m-%d} · dənəvərlik: 1 sətir = 1 götürmə hadisəsi",
        font=font(18),
        fill=MUTED,
    )

    fact = draw_table(
        draw,
        560,
        420,
        580,
        "fact_loan  (25 000 sətir)",
        [
            "loan_key      BIGINT  PK",
            "event_id      INTEGER UNIQUE (OLTP açarı)",
            "reader_key    INTEGER FK → dim_reader",
            "book_key      INTEGER FK → dim_book",
            "branch_key    INTEGER FK → dim_branch",
            "date_key      INTEGER FK → dim_date",
            "quantity      INTEGER CHECK 1..4",
            "revenue       DECIMAL(12,2) CHECK >= 0",
        ],
        color=(120, 40, 40),
    )

    date = draw_table(
        draw,
        70,
        120,
        400,
        "dim_date  (332)",
        [
            "date_key    INTEGER PK",
            "full_date   DATE UNIQUE",
            "year, month, day",
            "quarter, month_name",
            "weekday, is_weekend",
        ],
    )
    reader = draw_table(
        draw,
        1180,
        110,
        450,
        "dim_reader  (834 = 800 + 34)",
        [
            "reader_key  INTEGER PK",
            "reader_id   INTEGER (təbii açar)",
            "name        VARCHAR",
            "branch_key  FK → dim_branch",
            "plan        CHECK standart/premium",
            "valid_from, valid_to  (SCD2)",
            "is_current  BOOLEAN",
        ],
    )
    book = draw_table(
        draw,
        90,
        760,
        430,
        "dim_book  (300)",
        [
            "book_key   INTEGER PK",
            "book_id    INTEGER UNIQUE",
            "title      VARCHAR",
            "category   CHECK A/B/C/D",
            "price      DECIMAL(10,2)",
        ],
    )
    branch = draw_table(
        draw,
        1180,
        770,
        390,
        "dim_branch  (3)",
        [
            "branch_key  INTEGER PK",
            "branch_name VARCHAR UNIQUE",
            "Nəsimi / Binəqədi /",
            "Nərimanov",
        ],
    )

    connect(draw, (470, 300), (620, 420), "date_key", (-40, 0))
    connect(draw, (1180, 300), (1100, 420), "reader_key", (10, 0))
    connect(draw, (520, 800), (640, 680), "book_key", (-70, 0))
    connect(draw, (1180, 820), (1080, 680), "branch_key", (10, 0))

    draw.text(
        (40, 985),
        "Qeyd: bu rəqəmsal diaqramdır. Tapşırıq 3 üçün sxem kağızda əl ilə çəkilməli, "
        "küncündə ad, ID və tarix əl yazısı ilə olmalıdır.",
        font=font(17),
        fill=ACCENT,
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
