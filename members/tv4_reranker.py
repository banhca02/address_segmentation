"""TV4 — Method B: Jaro–Winkler on the variants supplied by the caller."""

from collections.abc import Sequence

from contracts import Candidate, Catalog, RankedCandidate, Rerank


def jaro_winkler_similarity(a: str, b: str) -> float:
    """Score normalized strings; bonus applies only when Jaro exceeds 0.7."""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0

    len_a, len_b = len(a), len(b)
    window = max(0, max(len_a, len_b) // 2 - 1)
    matched_a = []
    matched_b = [False] * len_b
    for i, char in enumerate(a):
        for j in range(max(0, i - window), min(len_b, i + window + 1)):
            if not matched_b[j] and char == b[j]:
                matched_a.append(char)
                matched_b[j] = True
                break

    matches = len(matched_a)
    if not matches:
        return 0.0
    in_b_order = (char for char, found in zip(b, matched_b) if found)
    transpositions = sum(x != y for x, y in zip(matched_a, in_b_order)) / 2
    jaro = (matches / len_a + matches / len_b + (matches - transpositions) / matches) / 3
    if jaro <= 0.7:
        return jaro

    prefix = 0
    for x, y in zip(a[:4], b[:4]):
        if x != y:
            break
        prefix += 1
    return jaro + prefix * 0.1 * (1.0 - jaro)


def rerank_jw(query: str, candidates: Sequence[Candidate]) -> list[RankedCandidate]:
    """Score each original candidate once; the caller sorts and accepts results."""
    if not query.strip():
        return [RankedCandidate(row, 0.0) for row in candidates]
    return [
        RankedCandidate(row, max(jaro_winkler_similarity(query, form)
                                 for form in (row.variant, *row.variants)))
        for row in candidates
    ]


def build(catalog: Catalog) -> Rerank:
    """No index is needed: both benchmarks supply the candidates to score."""
    return rerank_jw