"""Sxem faylını sətir nömrələri ilə çap edir (ekran görüntüsü üçün)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    text = (ROOT / "schema.sql").read_text(encoding="utf-8")
    for number, line in enumerate(text.splitlines(), start=1):
        print(f"{number:3d} | {line}")


if __name__ == "__main__":
    main()
