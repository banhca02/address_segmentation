"""TV4 owns this file: Method B."""

from contracts import Catalog, ComponentNotReady, Rerank


def build(catalog: Catalog) -> Rerank:
    """Return a scoring function for every supplied candidate."""
    raise ComponentNotReady("TV4: implement members/tv4_reranker.py")