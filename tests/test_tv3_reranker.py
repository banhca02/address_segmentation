import random
import unittest
from collections import deque

from contracts import Candidate, RankedCandidate, rank_key
from members.tv3_reranker import build, damerau_levenshtein_distance, damerau_levenshtein_similarity


def brute_force_distance(a, b, alphabet):
    seen, queue = {a: 0}, deque([a])
    while queue:
        s = queue.popleft()
        if s == b:
            return seen[s]
        moves = set()
        for i in range(len(s) + 1):
            for c in alphabet:
                moves.add(s[:i] + c + s[i:])
        for i in range(len(s)):
            moves.add(s[:i] + s[i + 1:])
            for c in alphabet:
                moves.add(s[:i] + c + s[i + 1:])
            if i + 1 < len(s):
                moves.add(s[:i] + s[i + 1] + s[i] + s[i + 2:])
        for t in moves:
            if t not in seen and len(t) <= max(len(a), len(b)) + 1:
                seen[t] = seen[s] + 1
                queue.append(t)
    raise AssertionError("unreachable")


class TV3Tests(unittest.TestCase):
    def test_distance_examples(self):
        cases = [("", "", 0), ("abc", "", 3), ("", "abc", 3), ("abc", "abc", 0),
                 ("ca", "ac", 1), ("ca", "abc", 2), ("abc", "ca", 2),
                 ("kitten", "sitting", 3), ("hmc", "hcm", 1), ("dng nai", "dong nai", 1),
                 ("nguyn", "nguyen", 1), ("oan hoang minh", "doan hoang minh", 1),
                 ("tran hung dao", "trna hung dao", 1)]
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                self.assertEqual(damerau_levenshtein_distance(a, b), expected)

    def test_matches_brute_force_on_small_strings(self):
        rnd = random.Random(2026)
        alphabet = "abc"
        for _ in range(300):
            a = "".join(rnd.choice(alphabet) for _ in range(rnd.randint(0, 4)))
            b = "".join(rnd.choice(alphabet) for _ in range(rnd.randint(0, 4)))
            with self.subTest(a=a, b=b):
                self.assertEqual(damerau_levenshtein_distance(a, b), brute_force_distance(a, b, alphabet))

    def test_metric_properties(self):
        rnd = random.Random(7)
        words = ["".join(rnd.choice("abcd ") for _ in range(rnd.randint(0, 8))) for _ in range(40)]
        for a in words:
            for b in words:
                d = damerau_levenshtein_distance(a, b)
                self.assertEqual(d, damerau_levenshtein_distance(b, a))
                self.assertLessEqual(abs(len(a) - len(b)), d)
                self.assertLessEqual(d, max(len(a), len(b)))
                for c in words[:10]:
                    self.assertLessEqual(d, damerau_levenshtein_distance(a, c) + damerau_levenshtein_distance(c, b))

    def test_similarity_examples(self):
        cases = [("", "", 0.0), ("", "abc", 0.0), ("hcm", "hcm", 1.0), ("hmc", "hcm", 2 / 3),
                 ("nguyn", "nguyen", 5 / 6), ("ab", "xy", 0.0)]
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                self.assertAlmostEqual(damerau_levenshtein_similarity(a, b), expected)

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

    def test_transposition_beats_plain_edit(self):
        candidates = (Candidate("Trần Hưng Đạo", "tran hung dao"), Candidate("Trần Huy Liệu", "tran huy lieu"))
        result = build({})("trna hung dao", candidates)
        self.assertEqual(min(result, key=rank_key).candidate.name, "Trần Hưng Đạo")
        self.assertAlmostEqual(result[0].score, 1 - 1 / 13)

    def test_blank_query_still_returns_one_score_per_candidate(self):
        candidate = Candidate("Hà Nội", "ha noi")
        self.assertEqual(build({})("  ", [candidate]), [RankedCandidate(candidate, 0.0)])
        self.assertEqual(build({})("ha noi", []), [])


if __name__ == "__main__":
    unittest.main()
