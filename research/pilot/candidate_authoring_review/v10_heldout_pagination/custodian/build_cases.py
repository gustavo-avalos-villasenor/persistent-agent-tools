"""Build the reserved synthetic case manifest before candidate submission."""

import argparse
import json
from pathlib import Path
from random import Random

from oracle import FAULTS, derive
from runner import V1, V2, canonical, script_for, verify_fixture


def cases(seed):
    rng = Random(seed)

    def page(first, count, token, status, width=1):
        rows = []
        for index in range(first, first + count):
            key = chr(0x10000 + rng.randrange(12))
            rows.append({"row_id": str(index), "customer_id": key * width,
                         "name": "名" * (width - 1) + chr(0x10400 + index), "email": key * width, "status": status})
        return {"records": rows, "next_cursor": token}

    def case(name, scenario, size, pages, status="active"):
        return {"case_id": name, "scenario": scenario,
                "inputs": {"status": status, "page_size": size}, "pages": pages}

    yield case("empty-directory", "success", 1, [page(0, 0, None, "active")])
    yield case("short-and-empty-pages", "success", 3, [
        page(0, 2, "", "active"), page(2, 0, "x /?🛰", "active"),
        page(2, 3, None, "active"),
    ])
    for limit_failure in (False, True):
        tokens = [f"opaque-{rng.randrange(1 << 50):013x}" for _ in range(10)]
        if not limit_failure:
            tokens[-1] = None
        yield case("over-limit" if limit_failure else "maximum",
                   "request_limit" if limit_failure else "success", 100,
                   [page(i * 100, 100, token, "inactive", 64)
                    for i, token in enumerate(tokens)], "inactive")
    yield case("cursor-cycle", "cycle", 2, [
        page(0, 1, "repeat", "active"), page(1, 1, "other", "active"),
        page(2, 0, "repeat", "active"),
    ])
    for fault, (scenario, _) in FAULTS.items():
        yield case(fault, scenario, 2,
                   [page(0, 1, "resume", "active"), {"fault": fault}])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    assigned = list(cases(args.seed))
    for item in assigned:
        expected = derive(item)
        for contract in (V1, V2):
            trace, payload_matches = verify_fixture(
                item, canonical(item["inputs"]), contract, script_for(item, contract), expected
            )
            if not payload_matches or canonical(trace) != canonical(expected.trace):
                raise ValueError(f"fixture preflight failed: {item['case_id']} under {contract}")
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump({"run_id": args.run_id, "cases": assigned}, stream, ensure_ascii=True)
        stream.write("\n")
    print(f"Validated {len(assigned)} cases under both contracts.")


if __name__ == "__main__":
    main()
