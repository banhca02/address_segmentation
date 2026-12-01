import unittest

from jaro_winkler import jaro_winkler_similarity, rerank_jw


class SimilarityTests(unittest.TestCase):
    def test_identity_empty_and_disjoint(self):
        for a, b, expected in [("hcm", "hcm", 1), ("", "", 0), ("hcm", "", 0), ("ab", "xy", 0)]:
            with self.subTest(a=a, b=b):
                self.assertEqual(jaro_winkler_similarity(a, b), expected)

    def test_prefix_and_transposition(self):
        self.assertAlmostEqual(jaro_winkler_similarity("martha", "marhta"), 0.9611111111)
        # Three-character strings have a zero-width Jaro matching window.
        self.assertAlmostEqual(jaro_winkler_similarity("hmc", "hcm"), 5 / 9)

    def test_prefix_cap_and_threshold(self):
        self.assertAlmostEqual(jaro_winkler_similarity("abcdef", "abcdeg"), 14 / 15)
        self.assertAlmostEqual(jaro_winkler_similarity("axxxxx", "ayyyyy"), 4 / 9)

    def test_one_character_and_repeated_letters(self):
        self.assertAlmostEqual(jaro_winkler_similarity("a", "ab"), 0.85)
        self.assertAlmostEqual(jaro_winkler_similarity("aaa", "aa"), 41 / 45)


class RerankingTests(unittest.TestCase):
    def test_alias_can_win_without_mutating_input(self):
        candidates = [
            {"name": "Hà Nội", "variant": "ha noi", "retrieval_score": 0.9},
            {"name": "Hồ Chí Minh", "variant": "ho chi minh", "retrieval_score": 0.5, "variants": ["hcm"]},
        ]
        ranked = rerank_jw("hcm", candidates)
        self.assertEqual([row["name"] for row in ranked], ["Hồ Chí Minh", "Hà Nội"])
        self.assertEqual(ranked[0]["matched_variant"], "hcm")
        self.assertEqual(ranked[0]["rerank_score"], 1.0)
        self.assertEqual(ranked[0]["variant"], "ho chi minh")
        self.assertEqual(ranked[0]["retrieval_score"], 0.5)
        self.assertNotIn("rerank_score", candidates[1])

    def test_ties_use_retrieval_then_name(self):
        candidates = [
            {"name": name, "variant": "ab", "retrieval_score": score}
            for name, score in [("C", 0.5), ("B", 0.9), ("A", 0.9)]
        ]
        self.assertEqual([row["name"] for row in rerank_jw("ab", candidates)], ["A", "B", "C"])

    def test_blank_query_and_no_candidates(self):
        self.assertEqual(rerank_jw("  ", [{"name": "A", "variant": "a", "retrieval_score": 1}]), [])
        self.assertEqual(rerank_jw("hcm", []), [])