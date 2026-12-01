"""Compare TV3 and TV4 on the official public data in two separate modes."""

import argparse
import json
import re
import unicodedata
from math import ceil
from pathlib import Path
from statistics import mean
from time import perf_counter

from contracts import FIELDS, Candidate, ComponentNotReady, rank_key
from solution import Solution, build_reranker


def load_public(path: Path):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("public.json must be a nonempty JSON array")
    for index, row in enumerate(rows):
        expected = row.get("result") if isinstance(row, dict) else None
        if (not isinstance(expected, dict) or set(expected) != set(FIELDS)
                or not isinstance(row.get("address"), str)
                or not all(isinstance(value, str) for value in expected.values())):
            raise ValueError(f"Invalid public sample at index {index}")
    catalog = {}
    for field in FIELDS:
        file = path.with_name(f"public_list_{field}.txt")
        catalog[field] = tuple(sorted({line.strip() for line in file.read_text(encoding="utf-8-sig").splitlines()
                                       if line.strip()}))
        if not catalog[field]:
            raise ValueError(f"Empty catalog: {file}")
    return rows, catalog


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return " ".join(re.sub(r"[^a-z0-9/]+", " ", "".join(c for c in folded if not unicodedata.combining(c))).split())


def full_scan(catalog, method):
    """Controlled input only, not TV1 preprocessing or the production pipeline."""
    rerank = build_reranker(method, catalog)
    candidates = {field: tuple(Candidate(name, normalize(name)) for name in catalog[field]) for field in FIELDS}
    expected_candidates = {field: set(rows) for field, rows in candidates.items()}
    # Fixed rules for comma-delimited public input, independent of member implementations.
    prefixes = (r"^(?:duong|pho|hem|ngo|ngach|kiet)\s+", r"^(?:phuong|xa)\s*|^[px]\s+",
                r"^(?:thanh\s*pho|tinh|tp)\s*|^t\s+")
    house = re.compile(r"^\d+[a-z]?(?:/\d+[a-z]?)*\s+")
    known_streets = {row.variant for row in candidates["street"]}

    def process(address):
        parts = address.split(",")
        if len(parts) != len(FIELDS):
            raise ValueError("Rerank-only mode expects exactly three comma-separated fields")
        result = {}
        for field, part, prefix in zip(FIELDS, parts, prefixes):
            query = normalize(part)
            if field == "street":
                while query and query not in known_streets:
                    shorter = re.sub(prefix, "", query) if not house.match(query) else house.sub("", query)
                    if shorter == query:
                        break
                    query = shorter
            else:
                query = re.sub(prefix, "", query).strip()
            if not query:
                result[field] = ""
                continue
            ranked = tuple(rerank(query, candidates[field]))
            expected = expected_candidates[field]
            if len(ranked) != len(expected) or {row.candidate for row in ranked} != expected:
                raise ValueError(f"{method}: reranker must return exactly one score per candidate ({field})")
            best = min(ranked, key=rank_key)
            result[field] = best.candidate.name if best.score > 0 else ""
        return result

    return process


def evaluate(rows, catalog, process):
    valid = {field: set(catalog[field]) | {""} for field in FIELDS}
    correct = dict.fromkeys(FIELDS, 0)
    errors, timings = [], []
    for i, row in enumerate(rows):
        start = perf_counter()
        actual = process(row["address"])
        timings.append((perf_counter() - start) * 1000)
        if (not isinstance(actual, dict) or set(actual) != set(FIELDS)
                or any(not isinstance(actual[field], str) or actual[field] not in valid[field] for field in FIELDS)):
            raise ValueError(f"Sample {i}: output must contain exactly three catalog names or empty strings")
        expected = row["result"]
        wrong = [field for field in FIELDS if actual[field] != expected[field]]
        for field in FIELDS:
            correct[field] += field not in wrong
        if wrong:
            errors.append({"index": i, "address": row["address"], "expected": expected,
                           "actual": actual, "wrong_fields": wrong})
    n = len(rows)
    return {"samples": n, "field_accuracy_pct": {field: 100 * correct[field] / n for field in FIELDS},
            "full_address_correct": n - len(errors), "full_address_accuracy_pct": 100 * (n - len(errors)) / n,
            "latency_ms": {"mean": mean(timings), "p95": sorted(timings)[ceil(0.95 * n) - 1],
                           "max": max(timings)}, "errors": errors}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_json", type=Path)
    parser.add_argument("--mode", choices=("rerank", "pipeline", "both"), required=True)
    parser.add_argument("--method", choices=("tv3", "tv4", "both"), default="both")
    parser.add_argument("--k", type=int, default=20, help="Top-K for pipeline only")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    modes = ("rerank", "pipeline") if args.mode == "both" else (args.mode,)
    methods = ("tv3", "tv4") if args.method == "both" else (args.method,)
    report = {}
    try:
        rows, catalog = load_public(args.public_json)
        for mode in modes:
            report[mode] = {}
            for method in methods:
                process = (full_scan(catalog, method) if mode == "rerank"
                           else Solution.from_catalog(catalog, method, k=args.k).process)
                report[mode][method] = evaluate(rows, catalog, process)
        if args.output:
            args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (ComponentNotReady, ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps({mode: {method: {k: v for k, v in stats.items() if k != "errors"}
                             for method, stats in results.items()} for mode, results in report.items()}, indent=2))


if __name__ == "__main__":
    main()