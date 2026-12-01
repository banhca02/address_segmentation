import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import benchmark_public
from contracts import Candidate, FieldPlan, RankedCandidate
from solution import Solution


CATALOG = {"street": ("Yên Phụ", "Đường Khác"), "ward": ("Tây Hồ",), "province": ("Hà Nội",)}
EXPECTED = {"street": "Yên Phụ", "ward": "Tây Hồ", "province": "Hà Nội"}
QUERY = "Đường Yên Phụ, Phường Tây Hồ, Thành phố Hà Nội"


def scores(query, rows):
    return [RankedCandidate(row, float(query == row.variant)) for row in rows]


class ScaffoldTests(unittest.TestCase):
    def test_pipeline_only_retrieves_unresolved_and_merges_aliases(self):
        first = Candidate("Yên Phụ", "yen phu", 0.5)
        plan = {"street": FieldPlan("unresolved", "yen phu", extra_candidates=(Candidate("Yên Phụ", "yp"),)),
                "ward": FieldPlan("missing"), "province": FieldPlan("resolved", name="Hà Nội")}
        retrieve = Mock(return_value=[first])
        rerank = Mock(side_effect=scores)
        select = Mock(return_value={**EXPECTED, "ward": ""})
        solution = Solution(lambda _: [plan], retrieve, rerank, select, k=7)
        self.assertEqual(solution.process(" some text "), {**EXPECTED, "ward": ""})
        retrieve.assert_called_once_with("yen phu", "street", 7)
        rerank.assert_called_once_with("yen phu", (Candidate("Yên Phụ", "yen phu", 0.5, ("yp",)),))
        self.assertEqual(set(select.call_args.args[0][0][1]), {"street"})
        self.assertEqual(solution.process(" "), dict.fromkeys(EXPECTED, ""))
        self.assertEqual(retrieve.call_count, 1)

    def test_full_scan_scores_every_catalog_candidate_even_on_exact(self):
        rerank = Mock(side_effect=scores)
        with patch.object(benchmark_public, "build_reranker", return_value=rerank):
            self.assertEqual(benchmark_public.full_scan(CATALOG, "tv3")(QUERY), EXPECTED)
        self.assertEqual([len(call.args[1]) for call in rerank.call_args_list], [2, 1, 1])

    def test_full_scan_rejects_reranker_that_discards_candidates(self):
        with patch.object(benchmark_public, "build_reranker", return_value=lambda q, rows: scores(q, rows)[:1]):
            with self.assertRaisesRegex(ValueError, "one score per candidate"):
                benchmark_public.full_scan(CATALOG, "tv4")(QUERY)

    def test_cli_reports_both_modes_with_public_format(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "public.json"
            path.write_text(json.dumps([{"address": QUERY, "result": EXPECTED}]), encoding="utf-8-sig")
            for field, values in CATALOG.items():
                path.with_name(f"public_list_{field}.txt").write_text("\n".join(values), encoding="utf-8-sig")
            dest = path.with_name("report.json")
            pipeline = Mock()
            pipeline.process.side_effect = lambda address: EXPECTED if address == QUERY else {}
            with (patch.object(benchmark_public, "build_reranker", return_value=scores),
                  patch.object(Solution, "from_catalog", return_value=pipeline), redirect_stdout(io.StringIO())):
                benchmark_public.main([str(path), "--mode", "both", "--output", str(dest)])
            report = json.loads(dest.read_text(encoding="utf-8"))
            self.assertEqual(set(report), {"rerank", "pipeline"})
            for mode in report.values():
                self.assertEqual(set(mode), {"tv3", "tv4"})
                self.assertTrue(all(row["full_address_correct"] == 1 for row in mode.values()))

            from contracts import ComponentNotReady
            message = io.StringIO()
            with (patch.object(benchmark_public, "build_reranker", side_effect=ComponentNotReady("TV3: pending")),
                  redirect_stderr(message), self.assertRaises(SystemExit)):
                benchmark_public.main([str(path), "--mode", "rerank"])
            self.assertIn("TV3: pending", message.getvalue())