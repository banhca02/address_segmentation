"""TV2 owns this file: candidate retrieval."""

from contracts import Catalog, ComponentNotReady, Retrieve


def build(catalog: Catalog) -> Retrieve:
    """Build indexes once; return retrieve(query, field, k)."""
    raise ComponentNotReady("TV2: implement members/tv2_retrieval.py")