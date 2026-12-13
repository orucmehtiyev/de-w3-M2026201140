"""Domeni və xam CSV-lərin profilini çap edir (ekran görüntüsü üçün)."""

from __future__ import annotations

import pandas as pd

from w3.config import (
    BRANCHES,
    DOMAIN,
    EVENT_ENTITY,
    ITEM_ENTITY,
    PERSON_ENTITY,
    RAW_CHANGES,
    RAW_EVENTS,
    RAW_ITEMS,
    RAW_PEOPLE,
    SID,
)


def main() -> None:
    frames = {
        "people": pd.read_csv(RAW_PEOPLE),
        "items": pd.read_csv(RAW_ITEMS),
        "events": pd.read_csv(RAW_EVENTS),
        "changes": pd.read_csv(RAW_CHANGES),
    }
    print(f"ID: {SID} | domen: {DOMAIN}")
    print(f"varlıqlar: {PERSON_ENTITY}, {ITEM_ENTITY}, {EVENT_ENTITY}")
    print(f"filiallar: {', '.join(BRANCHES)}")
    print()
    for name, frame in frames.items():
        print(f"--- {name}: {frame.shape[0]} sətir x {frame.shape[1]} sütun ---")
        print(frame.head(3).to_string(index=False))
        print()
    print("events tarix aralığı:", frames["events"]["event_date"].min(), "→", frames["events"]["event_date"].max())
    print("events filial payı:")
    print(frames["events"]["branch"].value_counts().to_string())


if __name__ == "__main__":
    main()
