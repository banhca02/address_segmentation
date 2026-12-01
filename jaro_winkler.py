"""Method B: rerank candidates that have already been normalized upstream."""

from collections.abc import Sequence
from itertools import chain
from typing import Any


def jaro_winkler_similarity(a: str, b: str) -> float:
    """Score two normalized strings; an empty string never matches."""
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


def rerank_jw(text: str, candidates: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Score each candidate without mutating its input or filtering by score.

    Candidates contain name, variant and retrieval_score. An optional variants
    list holds additional normalized forms supplied by the shared pipeline.
    The primary variant wins if several variants score equally.
    """
    if not text.strip():
        return []

    ranked = []
    for candidate in candidates:
        variants = chain((candidate["variant"],), candidate.get("variants", ()))
        score, variant = max(
            ((jaro_winkler_similarity(text, variant), variant) for variant in variants),
            key=lambda scored: scored[0],
        )
        ranked.append({**candidate, "rerank_score": score, "matched_variant": variant})

    ranked.sort(key=lambda row: (-row["rerank_score"], -row["retrieval_score"], row["name"]))
    return ranked