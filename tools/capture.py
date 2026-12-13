"""Ekran görüntüləri: real komanda çıxışını PNG-yə çevirir.

Hər PNG-nin başlığında `whoami`, tarix və tələbə ID-si görünür (tapşırıq tələbi).
Əlavə olaraq eyni mətn `.txt` kimi də yazılır.
"""

from __future__ import annotations

import datetime as dt
import getpass
import os
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screenshots"
STUDENT_ID = "M2026201140"

FONT_CANDIDATES = [
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
]

CAPTURES: dict[str, tuple[str, list[list[str]], int]] = {
    "01_domen": (
        "Tapşırıq 1 — domen və xam data profili",
        [[sys.executable, "-m", "tools.show_profile"]],
        165,
    ),
    "02_ddl": (
        "Tapşırıq 2 — ulduz sxemi DDL (schema.sql)",
        [[sys.executable, "-m", "tools.show_schema"]],
        165,
    ),
    "03_yukleme": (
        "Tapşırıq 3 — SQLAlchemy ilə yükləmə və bütövlük yoxlaması",
        [
            [sys.executable, "-m", "w3.load"],
            [sys.executable, "-m", "w3.verify"],
        ],
        165,
    ),
    "04_scd2": (
        "Tapşırıq 4 — SCD2 versiyaları və ən çox dəyişən oxucular",
        [[sys.executable, "-m", "tools.show_scd2"]],
        165,
    ),
    "05_sorgular": (
        "Tapşırıq 5 — analitik sorğular (a–e) və nəticələr",
        [[sys.executable, "-m", "w3.run_queries"]],
        200,
    ),
    "06_indeks": (
        "Tapşırıq 5f — indeksdən əvvəl/sonra EXPLAIN ANALYZE",
        [[sys.executable, "-m", "w3.index_experiment"]],
        200,
    ),
    "07_injection": (
        "Tapşırıq 6 — SQL injection: zəif vs parametrli sorğu",
        [[sys.executable, "-m", "w3.sql_injection_demo"]],
        200,
    ),
    "08_git": (
        "Git prosesi — mənalı commit tarixçəsi",
        [["git", "log", "--oneline", "--decorate"]],
        200,
    ),
}


def find_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def run(cmd: list[str]) -> str:
    env = os.environ | {"PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    output = (result.stdout or "") + (result.stderr or "")
    if result.returncode != 0:
        print(f"XƏBƏRDARLIQ: {' '.join(cmd)} → exit {result.returncode}")
    return output.rstrip("\n")


def wrap_all(text: str, width: int = 165) -> list[str]:
    lines: list[str] = []
    for line in text.splitlines():
        if not line:
            lines.append("")
            continue
        lines.extend(
            textwrap.wrap(line, width=width, replace_whitespace=False, drop_whitespace=False)
            or [""]
        )
    return lines


def render(name: str, title: str, header: list[str], body: str, wrap: int = 165) -> Path:
    font = find_font(15)
    line_height = 21
    lines = wrap_all(body, wrap)
    content = header + ["-" * 78] + lines
    max_chars = max((len(line) for line in content), default=80)
    width = min(max(1180, int(max_chars * 8.9) + 48), 3000)
    height = 32 + len(content) * line_height + 24

    image = Image.new("RGB", (width, height), (18, 18, 22))
    draw = ImageDraw.Draw(image)

    draw.rectangle([0, 0, width, 26], fill=(35, 40, 48))
    draw.text((14, 5), f"{name} — {title}", font=font, fill=(235, 235, 240))

    y = 34
    for index, line in enumerate(content):
        color = (120, 230, 160) if index < len(header) else (215, 215, 220)
        if line.startswith("-" * 10):
            color = (90, 90, 100)
        draw.text((16, y), line, font=font, fill=color)
        y += line_height

    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / f"{name}.png"
    image.save(png)
    (OUT / f"{name}.txt").write_text("\n".join(content) + "\n", encoding="utf-8")
    print(f"{png} ({width}x{height})")
    return png


def capture(name: str) -> None:
    title, commands, wrap = CAPTURES[name]
    header = [
        f"whoami: {run(['whoami']) or getpass.getuser()}",
        f"date:   {dt.datetime.now():%Y-%m-%d %H:%M}",
        f"ID:     {STUDENT_ID}",
        "cmds:   " + " && ".join(" ".join(cmd) for cmd in commands),
    ]
    body = "\n\n".join(f"$ {' '.join(cmd)}\n{run(cmd)}" for cmd in commands)
    render(name, title, header, body, wrap)


def main() -> None:
    names = sys.argv[1:] or list(CAPTURES)
    unknown = set(names) - set(CAPTURES)
    if unknown:
        raise SystemExit(f"naməlum capture: {sorted(unknown)}")
    for name in names:
        capture(name)


if __name__ == "__main__":
    main()
