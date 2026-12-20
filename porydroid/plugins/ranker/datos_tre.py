"""Adaptador de datos TRE para Ranker-X (lee core.tre_store de la base; no inventa nada).

Límite conocido: tre_store aplica `data/tre_move_changes.json` (cambios Hackrom de
movimientos) si existe. En este kit NO está, así que tipo/poder de los movimientos
son los de moves_tre.json sin esos cambios. PENDIENTE de la base.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from core import tre_store as S


class DatosTRE:
    """Implementa el contrato de `evaluacion.DatosVacios` con datos reales."""

    def move(self, nombre: str) -> Optional[Dict[str, Any]]:
        m = S.move(nombre) if nombre else None
        if not m:
            return None
        raw = m.get("raw") or []
        return {"name": m.get("name"), "type": m.get("type"),
                "category": m.get("category"), "power": m.get("power"),
                "priority": int(raw[6]) if len(raw) > 6 else None}  # raw[6] = prioridad (moves_tre.json)

    def nature(self, nombre: str) -> Optional[Dict[str, Any]]:
        if not nombre:
            return None
        from core import set_contract as SC
        n = SC._nature_by_name(nombre)
        return {"plus": n.get("plus"), "minus": n.get("minus")} if n else None


def resolver_ficha(nombre: str, forma: str = "") -> Optional[Dict[str, Any]]:
    """Ficha TRE (tre_store.form_card) de una especie/forma. ORDEN §4.1.

    Prueba el nombre de forma completo ("Mega Golisopod" ya viene en `nombre`, forma vacía),
    "{forma} {especie}", "{especie} {forma}" y la especie sola solo si no se pidió forma.
    Si se pidió una forma y no se encuentra, devuelve None (no se sustituye por la especie base).
    """
    nombre, forma = (nombre or "").strip(), (forma or "").strip()
    if not nombre:
        return None
    cands = []
    if forma:
        w = forma.split()
        if len(w) > 1:
            cands.append(f"{w[0]} {nombre} {' '.join(w[1:])}")  # "Mega" + "Charizard" + "X"
        cands += [f"{forma} {nombre}", f"{nombre} {forma}", f"{nombre}-{forma}", f"{forma}-{nombre}"]
    else:
        cands.append(nombre)
    for c in cands:
        card = S.form_card(c)
        if card:
            return card
    return None


def avisos_movepool(card: Optional[Dict[str, Any]], moves, nivel: int = 100) -> list:
    """Avisos por movimiento fuera del movepool TRE (movepools_tre.json); dicen solo eso (ORDEN §4.3)."""
    if not card:
        return []
    r = S.validate_moves(card["species"], [m for m in (moves or []) if m], nivel)
    if not r.get("found"):
        return []
    esp = card.get("form_name") or card["species"]
    return [f"«{m}» no figura en el movepool TRE de {esp}." for m in r["illegal"]]


def dex_de_especie(nombre: str, forma: str = "") -> Optional[Dict[str, Any]]:
    """Ficha {n,t1,t2,h,a,d,sa,sd,s} de una especie/forma TRE, o None si no existe."""
    card = resolver_ficha(nombre, forma)
    if not card:
        return None
    b, t = card["base_stats"], card["types"]
    return {"n": card["form_name"] or card["species"], "form_id": card.get("form_id"),
            "t1": t[0] if t else None,
            "t2": t[1] if len(t) > 1 else None,
            "h": b["hp"], "a": b["atk"], "d": b["def"], "sa": b["spa"], "sd": b["spd"], "s": b["spe"]}
