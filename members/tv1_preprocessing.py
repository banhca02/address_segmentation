"""TV1 owns this file: preparation and final selection."""

from contracts import Catalog, ComponentNotReady, Prepare, Select


def build(catalog: Catalog) -> tuple[Prepare, Select]:
    """Return prepare(address) and select(evaluated_plans); see README.

    TV1's selector preserves resolved names and returns an empty value for
    missing fields. For unresolved fields, it applies the agreed threshold
    to the rerank score, not the retrieval score, before choosing the result.
    """
    raise ComponentNotReady("TV1: implement members/tv1_preprocessing.py")