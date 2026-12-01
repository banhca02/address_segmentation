"""Shared interfaces. Change these only via a dedicated, reviewed PR."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal


Field = Literal["street", "ward", "province"]
FIELDS: tuple[Field, ...] = ("street", "ward", "province")
Catalog = Mapping[Field, tuple[str, ...]]
Address = dict[Field, str]


@dataclass(frozen=True)
class Candidate:
    name: str                # Original catalog label
    variant: str             # Normalized string for scoring
    retrieval_score: float = 0.0
    variants: tuple[str, ...] = ()


@dataclass(frozen=True)
class RankedCandidate:
    candidate: Candidate
    score: float             # Similarity in [0, 1], larger is better


@dataclass(frozen=True)
class FieldPlan:
    status: Literal["missing", "resolved", "unresolved"]
    query: str = ""
    name: str = ""
    extra_candidates: tuple[Candidate, ...] = ()


Plan = Mapping[Field, FieldPlan]
EvaluatedPlan = tuple[Plan, Mapping[Field, tuple[RankedCandidate, ...]]]
Prepare = Callable[[str], Sequence[Plan]]
Retrieve = Callable[[str, Field, int], Sequence[Candidate]]
Rerank = Callable[[str, Sequence[Candidate]], Sequence[RankedCandidate]]
Select = Callable[[Sequence[EvaluatedPlan]], Address]


class ComponentNotReady(NotImplementedError):
    """The corresponding member has not yet implemented the shared interface."""


def rank_key(row: RankedCandidate) -> tuple[float, float, str]:
    return -row.score, -row.candidate.retrieval_score, row.candidate.name