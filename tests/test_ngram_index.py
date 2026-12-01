import unittest

from ngram_index import NgramIndex, load_index, ngrams, normalize


class NgramIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = load_index("data")

    def test_normalize(self):
        self.assertEqual(normalize("  Đà   Nẵng "), "da nang")

    def test_ngrams_pad_word_boundary(self):
        self.assertIn(" n", ngrams("nguyen"))
        self.assertIn("n ", ngrams("nguyen"))

    def test_exact_name_ranks_first_with_score_1(self):
        top = self.index.retrieve_candidates("Lý Thường Kiệt", "street")[0]
        self.assertEqual(top["name"], "Lý Thường Kiệt")
        self.assertAlmostEqual(top["retrieval_score"], 1.0)

    def test_ocr_noise_keeps_answer_in_top_k(self):
        cases = [("Dng Nai", "province", "Đồng Nai"),
                 ("H Chi Mihn", "province", "Hồ Chí Minh"),
                 ("ặng Xuân Phong", "street", "Đặng Xuân Phong"),
                 ("Quy Nhn", "ward", "Quy Nhơn")]
        for text, field, answer in cases:
            names = [c["name"] for c in self.index.retrieve_candidates(text, field, k=10)]
            self.assertIn(answer, names, text)

    def test_empty_query_returns_nothing(self):
        self.assertEqual(self.index.retrieve_candidates("   ", "ward"), [])

    def test_k_limits_and_sorted(self):
        res = self.index.retrieve_candidates("nguyen", "street", k=5)
        self.assertLessEqual(len(res), 5)
        scores = [c["retrieval_score"] for c in res]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_duplicate_names_indexed_once(self):
        idx = NgramIndex()
        idx.build_ngram_index(["Hà Nội", "Hà Nội", ""], "province")
        self.assertEqual(len(idx.entries["province"]), 1)


if __name__ == "__main__":
    unittest.main()
