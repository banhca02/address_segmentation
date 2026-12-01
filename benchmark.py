"""Compare address pipelines on public.json using exact field equality.

Usage: python benchmark.py PATH_TO_PUBLIC_JSON NAME=MODULE:FACTORY [...]
Each zero-argument factory constructs an object with a process(address) method.
The JSON report includes individual mismatches and is not the official grade.
"""

import argparse
import json
from collections.abc import Callable, Sequence
from importlib import import_module
from math import ceil
from pathlib import Path
from statistics import mean
from time import perf_counter
from typing import Any


FIELDS = ("street", "ward", "province")


def evaluate(
    samples: Sequence[dict[str, Any]], process: Callable[[str], dict[str, str]]
) -> dict[str, Any]:
    """Time only process calls; return accuracy in percent and latency in ms."""
    if not samples:
        raise ValueError("Benchmark data must contain at least one sample")

    correct = dict.fromkeys(FIELDS, 0)
    errors = []
    timings = []
    for index, sample in enumerate(samples):
        address = sample["address"]
        expected = {field: sample["result"][field] for field in FIELDS}
        start = perf_counter()
        actual = process(address)
        timings.append((perf_counter() - start) * 1000)

        if not isinstance(actual, dict) or set(actual) != set(FIELDS):
            raise ValueError(f"Sample {index}: process() must return exactly {FIELDS}")
        wrong = [field for field in FIELDS if actual[field] != expected[field]]
        for field in FIELDS:
            correct[field] += field not in wrong
        if wrong:
            errors.append({
                "index": index, "address": address, "expected": expected,
                "actual": dict(actual), "wrong_fields": wrong,
            })

    count = len(samples)
    return {
        "sample_count": count,
        "field_accuracy_pct": {field: 100 * correct[field] / count for field in FIELDS},
        "full_address_accuracy_pct": 100 * (count - len(errors)) / count,
        "latency_ms": {
            "mean": mean(timings),
            "p95": sorted(timings)[ceil(0.95 * count) - 1],
            "max": max(timings),
        },
        "errors": errors,
    }


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_json", type=Path)
    parser.add_argument("pipelines", nargs="+", metavar="NAME=MODULE:FACTORY")
    parser.add_argument("--output", type=Path, help="Write the report as UTF-8 JSON")
    args = parser.parse_args(argv)

    samples = json.loads(args.public_json.read_text(encoding="utf-8-sig"))
    if not isinstance(samples, list) or not samples:
        parser.error("public_json must contain a non-empty list of samples")

    report = {}
    for spec in args.pipelines:
        name, eq, target = spec.partition("=")
        module, colon, factory_name = target.partition(":")
        if not (name and eq and module and colon and factory_name) or name in report:
            parser.error(f"Expected a unique NAME=MODULE:FACTORY, got {spec!r}")
        factory = getattr(import_module(module), factory_name)
        start = perf_counter()
        solution = factory()
        init_ms = (perf_counter() - start) * 1000
        report[name] = {"init_ms": init_ms, **evaluate(samples, solution.process)}

    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()