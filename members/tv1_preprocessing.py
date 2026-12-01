"""TV1 owns this file: preparation and final selection."""

from contracts import Catalog, ComponentNotReady, Prepare, Select


def build(catalog: Catalog) -> tuple[Prepare, Select]:
    """Return prepare(address) and select(evaluated_plans); see README."""
    raise ComponentNotReady("TV1: implement members/tv1_preprocessing.py")