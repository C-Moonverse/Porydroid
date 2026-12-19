"""
Valoración de una posición para Maestro-& (0.4.0).

`position_value` (PoryBattle) solo mira la VIDA restante de cada equipo. Esto añade, con pesos
configurables por perfil, cuatro criterios de estrategia. Todos van de -1 a +1 desde el punto de
vista del USUARIO y se calculan con lo que el motor ya expone (daño esperado, velocidad, vivos):

  vivos      Pokémon vivos del usuario menos los del rival, sobre el equipo más grande.
             Un Pokémon con poca vida sigue valiendo más que su vida: puede absorber un golpe o cambiar.
  matchup    Cara a cara de los activos: fracción de la vida máxima del rival que le quita tu mejor
             movimiento, menos la que te quita el suyo. Recoge ventaja de tipos y de estadísticas.
  velocidad  +1 si tu activo actúa antes que el del rival (empate: el usuario, como en el motor), -1 si no.
  reserva    Calidad del banquillo: el mejor cara a cara que tendría algún suplente tuyo contra el activo
             rival, menos el mejor del suplente rival contra tu activo (entre 2). Mide si tienes respuesta.

Con matchup, velocidad y reserva, si algún activo ha caído (reemplazo pendiente) el cara a cara no existe
todavía y vale 0: no se inventa.

valor = (1 - suma_pesos) * valor_de_vida + suma(peso_i * criterio_i)  → sigue en [-1, 1].
Con `pesos` vacío devuelve EXACTAMENTE position_value (el comportamiento de 0.3.0).

IMPORTANTE: los pesos de los perfiles incluidos son puntos de partida razonados, NO calibrados con partidas
etiquetadas (eso es M4). Cambiarlos cambia las precisiones.
"""
from typing import Dict

import _bootstrap  # noqa: F401
from porybattle_engine import expected_damage, position_value  # noqa: E402
from perfil import TERMINOS  # noqa: E402


def _acotar(x: float) -> float:
    return max(-1.0, min(1.0, x))


def _golpe(att, dfn) -> float:
    """Fracción de la vida máxima de `dfn` que le quita el mejor movimiento de `att` (0..1)."""
    mejor = max((expected_damage(att, dfn, m) for m in att.moves), default=0.0)
    return min(1.0, mejor / max(1, dfn.max_hp))


def _cara_a_cara(att, dfn) -> float:
    return _acotar(_golpe(att, dfn) - _golpe(dfn, att))


def _vivos(b) -> float:
    u = sum(1 for m in b.user_team if m.alive)
    e = sum(1 for m in b.enemy_team if m.alive)
    return _acotar((u - e) / max(len(b.user_team), len(b.enemy_team)))


def _matchup(b) -> float:
    if not (b.user.alive and b.enemy.alive):
        return 0.0
    return _cara_a_cara(b.user, b.enemy)


def _velocidad(b) -> float:
    if not (b.user.alive and b.enemy.alive):
        return 0.0
    return 1.0 if b.user.stats["spe"] >= b.enemy.stats["spe"] else -1.0


def _mejor_suplente(equipo, idx, rival) -> float:
    if not rival.alive:
        return 0.0
    cand = [_cara_a_cara(m, rival) for i, m in enumerate(equipo) if i != idx and m.alive]
    return max(cand) if cand else 0.0


def _reserva(b) -> float:
    if not (b.user.alive and b.enemy.alive):
        return 0.0            # reemplazo pendiente: un lado se compararía y el otro no
    return _acotar((_mejor_suplente(b.user_team, b.user_idx, b.enemy)
                    - _mejor_suplente(b.enemy_team, b.enemy_idx, b.user)) / 2.0)


_CRITERIOS = {"vivos": _vivos, "matchup": _matchup, "velocidad": _velocidad, "reserva": _reserva}
assert set(_CRITERIOS) == set(TERMINOS)


def terminos(b) -> Dict[str, float]:
    """Los cuatro criterios de la posición, para explicar o depurar."""
    return {k: f(b) for k, f in _CRITERIOS.items()}


def valor(b, pesos: dict) -> float:
    """Valor de la posición para el usuario en [-1, 1] (ver el docstring del módulo)."""
    base = position_value(b)
    if b.finished or not pesos:
        return base                      # fin de partida o sin criterios: solo cuenta quién ganó / la vida
    total = sum(pesos.values())
    if total <= 0:
        return base
    return _acotar((1.0 - total) * base + sum(w * _CRITERIOS[k](b) for k, w in pesos.items() if w))
