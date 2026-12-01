"""Shared wiring only; member algorithms live in members/."""

from contracts import FIELDS, Address, Candidate, Catalog, Prepare, Rerank, Retrieve, Select, rank_key
from members import tv1_preprocessing, tv2_retrieval, tv3_reranker, tv4_reranker


def build_reranker(method: str, catalog: Catalog) -> Rerank:
    builders = {"tv3": tv3_reranker.build, "tv4": tv4_reranker.build}
    if method not in builders:
        raise ValueError(f"Unknown method: {method}")
    return builders[method](catalog)


class Solution:
    def __init__(self, prepare: Prepare, retrieve: Retrieve, rerank: Rerank, select: Select, *, k: int = 20):
        if k < 1:
            raise ValueError("k must be positive")
        self.prepare, self.retrieve, self.rerank, self.select = prepare, retrieve, rerank, select
        self.k = k

    @classmethod
    def from_catalog(cls, catalog: Catalog, method: str, *, k: int = 20):
        prepare, select = tv1_preprocessing.build(catalog)
        return cls(prepare, tv2_retrieval.build(catalog), build_reranker(method, catalog), select, k=k)

    def process(self, address: str) -> Address:
        if not address.strip():
            return dict.fromkeys(FIELDS, "")
        evaluated = []
        for plan in self.prepare(address):
            ranked = {}
            for field in FIELDS:
                state = plan[field]
                if state.status != "unresolved" or not state.query.strip():
                    continue
                candidates: dict[str, Candidate] = {}
                for row in (*self.retrieve(state.query, field, self.k), *state.extra_candidates):
                    if row.name not in candidates:
                        candidates[row.name] = row
                        continue
                    previous = candidates[row.name]
                    variants = tuple(dict.fromkeys((*previous.variants, row.variant, *row.variants)))
                    candidates[row.name] = Candidate(previous.name, previous.variant,
                                                     max(previous.retrieval_score, row.retrieval_score),
                                                     tuple(v for v in variants if v != previous.variant))
                if candidates:
                    ranked[field] = tuple(sorted(self.rerank(state.query, tuple(candidates.values())), key=rank_key))
            evaluated.append((plan, ranked))
        return self.select(evaluated) if evaluated else dict.fromkeys(FIELDS, "")