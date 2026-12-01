"""TV3 owns this file: Method A."""

from contracts import Catalog, ComponentNotReady, Rerank


def build(catalog: Catalog) -> Rerank:
    """Return a scoring function for every supplied candidate."""
    raise ComponentNotReady("TV3: implement members/tv3_reranker.py")