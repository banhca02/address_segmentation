"""TV2 owns this file: candidate retrieval (N-gram inverted index, Top-K by Dice)."""

import re
import unicodedata
from collections import defaultdict

from contracts import FIELDS, Candidate, Catalog, Retrieve

NGRAM_SIZES = (2, 3)  # Chọn theo đo Recall@K: (2,3) giữ ≥99,8% ở K=50 với 40% lỗi ký tự.


def normalize(text: str) -> str:
    """Không dấu, chữ thường, chỉ giữ a-z0-9/ và khoảng trắng đơn (cùng quy tắc benchmark_public)."""
    folded = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9/]+", " ", folded).split())


def ngrams(text: str) -> set[str]:
    """N-gram trên chuỗi đệm khoảng trắng hai đầu để giữ ranh giới từ."""
    padded = f" {text} "
    return {padded[i:i + n] for n in NGRAM_SIZES for i in range(len(padded) - n + 1)}


def build(catalog: Catalog) -> Retrieve:
    """Build indexes once; return retrieve(query, field, k)."""
    entries = {}   # field -> [(Candidate without score, gram count)]
    postings = {}  # field -> gram -> [entry id]
    for field in FIELDS:
        entries[field], postings[field] = [], defaultdict(list)
        for name in dict.fromkeys(catalog.get(field, ())):
            variant = normalize(name)
            if not variant:
                continue
            grams = ngrams(variant)
            for gram in grams:
                postings[field][gram].append(len(entries[field]))
            entries[field].append((name, variant, len(grams)))

    def retrieve(query: str, field: str, k: int) -> list[Candidate]:
        if field not in postings:
            raise ValueError(f"Unknown field: {field!r}")
        query = normalize(query)
        if not query or k < 1:
            return []
        q_grams = ngrams(query)
        shared = defaultdict(int)
        for gram in q_grams:
            for idx in postings[field].get(gram, ()):
                shared[idx] += 1
        rows = []
        for idx, count in shared.items():
            name, variant, size = entries[field][idx]
            rows.append(Candidate(name, variant, 2 * count / (len(q_grams) + size)))
        rows.sort(key=lambda c: (-c.retrieval_score, c.name))
        return rows[:k]

    return retrieve
