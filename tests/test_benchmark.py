import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from benchmark import evaluate, main


EXPECTED = {"street": "Yên Phụ", "ward": "Tây Hồ", "province": "Hà Nội"}


class FixtureSolution:
    def process(self, address):
        return EXPECTED if address == "hit" else {**EXPECTED, "ward": ""}


class BenchmarkTests(unittest.TestCase):
    def test_accuracy_errors_and_latency(self):
        samples = [{"address": address, "result": EXPECTED} for address in ("hit", "miss")]
        with patch("benchmark.perf_counter", side_effect=[0, 0.001, 0.010, 0.013]):
            report = evaluate(samples, FixtureSolution().process)
        self.assertEqual(report["field_accuracy_pct"], {"street": 100, "ward": 50, "province": 100})
        self.assertEqual(report["full_address_accuracy_pct"], 50)
        self.assertEqual(report["errors"][0]["wrong_fields"], ["ward"])
        self.assertAlmostEqual(report["latency_ms"]["mean"], 2)
        self.assertAlmostEqual(report["latency_ms"]["p95"], 3)
        self.assertAlmostEqual(report["latency_ms"]["max"], 3)

    def test_empty_data_and_invalid_output(self):
        with self.assertRaises(ValueError):
            evaluate([], FixtureSolution().process)
        with self.assertRaises(ValueError):
            evaluate([{"address": "hit", "result": EXPECTED}], lambda _: {})

    def test_cli_loads_factory_and_writes_report(self):
        with TemporaryDirectory() as directory:
            data = Path(directory) / "public.json"
            output = Path(directory) / "report.json"
            data.write_text(json.dumps([{"address": "miss", "result": EXPECTED}]), encoding="utf-8")
            main([str(data), f"fixture={__name__}:FixtureSolution", "--output", str(output)])
            report = json.loads(output.read_text(encoding="utf-8"))["fixture"]
        self.assertEqual(report["sample_count"], 1)
        self.assertGreaterEqual(report["init_ms"], 0)
        self.assertEqual(report["errors"][0]["expected"], EXPECTED)