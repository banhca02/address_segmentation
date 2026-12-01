import unittest

from contracts import Candidate, RankedCandidate, rank_key
from members.tv4_reranker import build, jaro_winkler_similarity


class TV4Tests(unittest.TestCase):
    def test_similarity_examples(self):
        cases = [("", "", 0), ("hcm", "hcm", 1), ("ab", "xy", 0),
                 ("martha", "marhta", 0.9611111111), ("hmc", "hcm", 5 / 9),
                 ("abcdef", "abcdeg", 14 / 15), ("axxxxx", "ayyyyy", 4 / 9),
                 ("a", "ab", 0.85), ("aaa", "aa", 41 / 45)]
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                self.assertAlmostEqual(jaro_winkler_similarity(a, b), expected)

    def test_uses_best_variant_and_keeps_even_zero_scores(self):
        candidates = (Candidate("Khác", "xyz", 0.9),
                      Candidate("Hồ Chí Minh", "ho chi minh", 0.5, ("hcm",)))
        result = build({})("hcm", candidates)
        self.assertEqual(len(result), 2)
        for row, candidate in zip(result, candidates):
            self.assertIs(row.candidate, candidate)
        self.assertEqual(result[0].score, 0.0)
        self.assertEqual(result[1].score, 1.0)
        self.assertEqual(min(result, key=rank_key).candidate.name, "Hồ Chí Minh")

    def test_blank_query_still_returns_one_score_per_candidate(self):
        candidate = Candidate("Hà Nội", "ha noi")
        self.assertEqual(build({})("  ", [candidate]), [RankedCandidate(candidate, 0.0)])
        self.assertEqual(build({})("ha noi", []), [])