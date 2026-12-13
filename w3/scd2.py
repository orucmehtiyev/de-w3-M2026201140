"""SCD Type 2 — oxucu ölçüsünün versiyalaşdırılması.

`changes` faylında hər sətir bir atribut dəyişikliyidir (filial və/və ya plan).
Hər dəyişiklik yeni versiya açır: köhnə versiya `valid_to = changed_at - 1 gün`
ilə bağlanır, yeni versiya `valid_from = changed_at` ilə açılır. Cari versiyada
`valid_to = NULL`, `is_current = TRUE`.
"""

from __future__ import annotations

import pandas as pd

from w3.config import DATA_START, RAW_CHANGES, RAW_PEOPLE


def build_reader_dim() -> pd.DataFrame:
    people = pd.read_csv(RAW_PEOPLE)
    changes = pd.read_csv(RAW_CHANGES, parse_dates=["changed_at"])
    start = pd.Timestamp(DATA_START)

    by_person = {pid: grp.sort_values("changed_at") for pid, grp in changes.groupby("person_id")}
    rows: list[dict[str, object]] = []
    key = 0

    for person in people.itertuples(index=False):
        key += 1
        valid_from = start
        branch = person.branch
        plan = person.plan
        history = by_person.get(person.person_id, pd.DataFrame())

        for change in history.itertuples(index=False):
            # No-op dəyişiklik (eyni filial + eyni plan) yeni versiya açmır:
            # SCD2 yalnız real atribut dəyişikliyində versiyalaşdırmalıdır.
            if change.new_branch == branch and change.new_plan == plan:
                continue
            rows.append(
                {
                    "reader_key": key,
                    "reader_id": person.person_id,
                    "name": person.name,
                    "branch": branch,
                    "plan": plan,
                    "valid_from": valid_from,
                    "valid_to": change.changed_at - pd.Timedelta(days=1),
                    "is_current": False,
                }
            )
            key += 1
            valid_from = change.changed_at
            branch = change.new_branch
            plan = change.new_plan

        rows.append(
            {
                "reader_key": key,
                "reader_id": person.person_id,
                "name": person.name,
                "branch": branch,
                "plan": plan,
                "valid_from": valid_from,
                "valid_to": pd.NaT,
                "is_current": True,
            }
        )

    dim = pd.DataFrame(rows)
    _validate(dim)
    return dim


def _validate(dim: pd.DataFrame) -> None:
    assert dim["reader_key"].is_unique, "reader_key unikal deyil"
    current = dim.loc[dim["is_current"]]
    assert current["reader_id"].is_unique, "bir oxucunun 2 cari versiyası var"
    assert dim["valid_from"].notna().all()
    closed = dim.loc[~dim["is_current"]]
    assert (closed["valid_to"] >= closed["valid_from"]).all(), "valid_to < valid_from"
    # Versiyalar üst-üstə düşməməlidir
    for _, grp in dim.groupby("reader_id"):
        grp = grp.sort_values("valid_from")
        ends = grp["valid_to"].shift(1)
        starts = grp["valid_from"]
        overlap = (ends.notna()) & (starts <= ends)
        assert not overlap.any(), "versiyalar üst-üstə düşür"


if __name__ == "__main__":
    dim = build_reader_dim()
    print(dim.shape)
    print(dim.head().to_string())
    print("Cari versiyalar:", int(dim["is_current"].sum()))
