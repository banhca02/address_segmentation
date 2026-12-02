from collections.abc import Sequence
from functools import lru_cache

from contracts import Candidate, Catalog, RankedCandidate, Rerank


def damerau_levenshtein_distance(a: str, b: str) -> int:
    if a == b:
        return 0
    len_a, len_b = len(a), len(b)
    if not len_a:
        return len_b
    if not len_b:
        return len_a

    infinity = len_a + len_b
    h = [[infinity] * (len_b + 2) for _ in range(len_a + 2)]
    for i in range(len_a + 1):
        h[i + 1][1] = i
    for j in range(len_b + 1):
        h[1][j + 1] = j

    last_row: dict[str, int] = {}
    for i in range(1, len_a + 1):
        char_a = a[i - 1]
        above, current = h[i], h[i + 1]
        last_col = 0
        for j in range(1, len_b + 1):
            char_b = b[j - 1]
            k = last_row.get(char_b, 0)
            l = last_col
            if char_a == char_b:
                cost = 0
                last_col = j
            else:
                cost = 1
            best = above[j] + cost
            if current[j] + 1 < best:
                best = current[j] + 1
            if above[j + 1] + 1 < best:
                best = above[j + 1] + 1
            swap = h[k][l] + (i - k - 1) + 1 + (j - l - 1)
            if swap < best:
                best = swap
            current[j + 1] = best
        last_row[char_a] = i
    return h[len_a + 1][len_b + 1]


@lru_cache(maxsize=1 << 16)
def damerau_levenshtein_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return 1.0 - damerau_levenshtein_distance(a, b) / max(len(a), len(b))


def rerank_dl(query: str, candidates: Sequence[Candidate]) -> list[RankedCandidate]:
    if not query.strip():
        return [RankedCandidate(row, 0.0) for row in candidates]
    return [
        RankedCandidate(row, max(damerau_levenshtein_similarity(query, form)
                                 for form in (row.variant, *row.variants)))
        for row in candidates
    ]


def build(catalog: Catalog) -> Rerank:
    return rerank_dl
