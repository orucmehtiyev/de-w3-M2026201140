"""Bütün Həftə 3 addımlarını sıra ilə icra edir.

1. `w3.load` — DDL + ölçülər + SCD2 + fakt (bazani sıfırdan qurur)
2. `w3.run_queries` — bütün analitik SQL faylları (nəticələr `artifacts/results/`)
3. `w3.index_experiment` — indeksdən əvvəl/sonra EXPLAIN ANALYZE
4. `w3.sql_injection_demo` — zəif vs parametrli sorğu (lokal surət bazada)
"""

from __future__ import annotations

import json

from w3 import index_experiment, load, run_queries, sql_injection_demo, verify
from w3.config import ARTIFACTS


def main() -> None:
    counts = load.main()
    timings = run_queries.main()
    checks = verify.main()
    index_result = index_experiment.main()
    sql_injection_demo.main()

    summary = {
        "row_counts": counts,
        "verify": checks,
        "query_timings": timings,
        "index_experiment": index_result,
    }
    (ARTIFACTS / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\nBütün addımlar tamamlandı. Xülasə: artifacts/summary.json")


if __name__ == "__main__":
    main()
