import unittest

from contracts import Candidate
from members.tv2_retrieval import build, ngrams, normalize
from solution import Solution

CATALOG = {
    "street": ("Lý Thường Kiệt", "Đặng Xuân Phong", "Nguyễn Trãi", "Nguyễn Huệ", "3 Tháng 2", "Lý Thường Kiệt"),
    "ward": ("Quy Nhơn", "Quy Nhơn Bắc", "Diên Hồng"),
    "province": ("Đồng Nai", "Hồ Chí Minh", "Đà Nẵng"),
}


class Tv2RetrievalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retrieve = staticmethod(build(CATALOG))

    def test_normalize_matches_shared_convention(self):
        self.assertEqual(normalize("  Đà   Nẵng. "), "da nang")
        self.assertEqual(normalize("Hẻm 12/3B"), "hem 12/3b")

    def test_ngrams_pad_word_boundary(self):
        self.assertTrue({" n", "n ", " ng"} <= ngrams("nguyen"))

    def test_exact_name_first_with_score_1(self):
        top = self.retrieve("Lý Thường Kiệt", "street", 5)[0]
        self.assertEqual(top, Candidate("Lý Thường Kiệt", "ly thuong kiet", 1.0))

    def test_noisy_queries_keep_answer_in_top_k(self):
        cases = [("Dng Nai", "province", "Đồng Nai"), ("H Chi Mihn", "province", "Hồ Chí Minh"),
                 ("ặng Xuân Phong", "street", "Đặng Xuân Phong"), ("quy nhn", "ward", "Quy Nhơn"),
                 ("3 thang2", "street", "3 Tháng 2")]
        for query, field, answer in cases:
            with self.subTest(query=query):
                self.assertIn(answer, [c.name for c in self.retrieve(query, field, 3)])

    def test_contract_k_limit_scores_order_and_catalog_names(self):
        rows = self.retrieve("nguyen", "street", 2)
        self.assertLessEqual(len(rows), 2)
        self.assertTrue(all(isinstance(r, Candidate) and r.name in CATALOG["street"] for r in rows))
        self.assertTrue(all(0 <= r.retrieval_score <= 1 for r in rows))
        keys = [(-r.retrieval_score, r.name) for r in rows]
        self.assertEqual(keys, sorted(keys))

    def test_deterministic_and_deduplicated(self):
        rows = self.retrieve("ly thuong", "street", 10)
        self.assertEqual(rows, self.retrieve("ly thuong", "street", 10))
        self.assertEqual(len({r.name for r in rows}), len(rows))

    def test_empty_query_and_bad_k_return_nothing(self):
        self.assertEqual(self.retrieve("  ,. ", "ward", 5), [])
        self.assertEqual(self.retrieve("quy nhon", "ward", 0), [])

    def test_unknown_field_raises(self):
        with self.assertRaises(ValueError):
            self.retrieve("x", "district", 5)

    def test_plugs_into_solution(self):
        from contracts import FieldPlan, RankedCandidate
        plan = {"street": FieldPlan("missing"), "ward": FieldPlan("missing"),
                "province": FieldPlan("unresolved", "dong nai")}
        rerank = lambda q, rows: [RankedCandidate(r, float(r.variant == q)) for r in rows]
        select = lambda plans: {"street": "", "ward": "", "province": plans[0][1]["province"][0].candidate.name}
        solution = Solution(lambda _: [plan], self.retrieve, rerank, select, k=5)
        self.assertEqual(solution.process("Dong Nai")["province"], "Đồng Nai")


if __name__ == "__main__":
    unittest.main()
