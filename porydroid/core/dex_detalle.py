"""Ficha de la Dex (base de Porydroid). Extraída de core/api.py al retirar los módulos de análisis.
get_pokemon y get_pokemon_detail: la base no depende del plugin de análisis para mostrar la ficha."""
from typing import Any, Callable, Dict, List, Optional
from .data_loader import DataLoader
from .spreads import recommend_spreads, recommend_coverage, SPREADS, best_role_for_mon
from .evolution import format_evolution
from .pokemon import (
    full_stats, get_item_effect, ability_display_name,
    find_exclusive_items_for_pokemon, nature_description,
)

_loader: Optional[DataLoader] = None

def _get_loader() -> DataLoader:
    global _loader
    if _loader is None:
        _loader = DataLoader()
    return _loader

def get_pokemon(name: str) -> Optional[Dict[str, Any]]:
    return _get_loader().get_pokemon(name)

def get_pokemon_detail(name: str) -> Optional[Dict[str, Any]]:
    """Dex detail bundle for UI."""
    loader = _get_loader()
    from . import tre_store as _ts
    dex = _ts.dex_payload(name) or loader.get_pokemon(name)   # TREGuia primero; dex.json solo como respaldo
    if not dex:
        return None
    obt = loader.get_obtencion(name) if hasattr(loader, "get_obtencion") else None
    evo = _ts.evolution_lines(dex["n"]) or format_evolution(dex["n"])
    exclusives = find_exclusive_items_for_pokemon(dex["n"])
    spreads = recommend_spreads(dex, top_n=5)
    coverage = recommend_coverage(dex, max_types=4)
    return {
        "dex": dex,
        "obtencion": obt,
        "evolution_lines": evo,
        "exclusive_items": exclusives,
        "recommended_spreads": spreads,
        "recommended_coverage": coverage,
        "obtain_tre": _ts.obtain(dex["n"]),
    }
