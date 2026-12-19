"""
Maestro-& — análisis POST-COMBATE de decisiones a partir del log.

Principio: nada de esto corre durante la batalla. Se reproduce el log con el motor
determinista y, en cada decisión del jugador, se evalúan TODAS las acciones legales
(movimientos, cambios) y se compara el valor de la posición resultante. La precisión de una
decisión es el valor de la elegida frente a la mejor disponible.

Dos ejes configurables por perfil (por defecto, el comportamiento de 0.3.0):
  - `horizonte`: rondas que se simulan por acción. Con 1 se mira solo la ronda siguiente; con N>1
    se juega la acción y se continúa N-1 rondas con la mejor acción a una ronda ("juego voraz"),
    y se valora la posición final. Así un cambio que no luce hoy pero rinde mañana se ve.
  - `pesos`: criterios de estrategia además de la vida (ver valoracion.py).

Entorno controlado ("sandbox"):
  - Corre en un proceso aparte con prioridad baja (nice) para no afectar al resto de la app.
  - Presupuesto de nodos: cada simulación de una acción cuenta. Si se agota, el análisis
    se marca como parcial y no se inventa el resto. El turno que se interrumpe se DESCARTA
    entero: puntuarlo contra un subconjunto de las acciones daría una precisión falsa.
  - Límite de tiempo: si el proceso no responde, se devuelve error, no un resultado a medias.
  - Si el proceso muere sin dar resultado, se devuelve un error que lo dice (no se espera al
    límite de tiempo para descubrirlo).

Contrato del resultado: ver esquema.py (v1) y tests/fixtures/resultado_v1.json.

Alcance declarado: solo acciones de movimiento y cambio. Objetos de combate, movimientos
de estado con efecto, clima y terreno NO se evalúan (no hay datos estructurados aún).
"""
import multiprocessing as mp
import os
import queue
import time
from typing import Any, Dict, Optional

import _bootstrap  # noqa: F401  (Porydroid + PoryBattle)
from porybattle_engine import Battle, position_value, replay  # noqa: E402,F401
from core import tre_store as S  # noqa: E402
from perfil import cargar as _cargar  # noqa: E402
from valoracion import valor as _valor  # noqa: E402
from esquema import ESQUEMA_VERSION  # noqa: E402

CFG = _cargar("base")   # perfil por defecto (se mantiene por compatibilidad)

ALCANCE = "movimientos y cambios; sin objetos, estados, clima ni terreno"


def _key(a: dict) -> str:
    # nombre normalizado: el log y el catálogo no siempre usan la misma capitalización
    return f"move:{S.norm(a['name'])}" if a["kind"] == "move" else f"switch:{a['index']}"


def _precision(best_val: float, chosen_val: float, valor_rango: float = None) -> float:
    rango = valor_rango or CFG["valor_rango"]   # position_value va de -1 a 1
    diff = max(0.0, best_val - chosen_val)
    return max(0.0, min(100.0, 100.0 * (1.0 - diff / rango)))


def _num(x: float, decimales: int, signo: bool = False) -> str:
    """Número con coma decimal (texto en español)."""
    return f"{x:{'+' if signo else ''}.{decimales}f}".replace(".", ",")


def explicar(d: dict, valor_rango: float, horizonte: int = 1) -> str:
    """Motivo de una decisión, escrito SOLO con valores ya calculados (sin simular nada).

    Usa los números tal como quedan guardados en la decisión, para que el texto y el JSON
    nunca se contradigan.
    """
    perdida = round(d["valor_mejor"] - d["valor_elegida"], 3)
    ambito = "valor de posición" if horizonte == 1 else f"valor de posición a {horizonte} rondas"
    return (f"Turno {d['turno']}: elegiste {d['elegida']} ({ambito} {_num(d['valor_elegida'], 3, True)}); "
            f"{d['mejor']} lo dejaba en {_num(d['valor_mejor'], 3, True)}. "
            f"Pierdes {_num(perdida, 3)} sobre un rango de {valor_rango:g}: precisión {_num(d['precision'], 1)} %.")


def _validar_presupuesto(budget_nodes, cfg: dict) -> int:
    if budget_nodes is None:
        return cfg["presupuesto_nodos"]
    if isinstance(budget_nodes, bool) or not isinstance(budget_nodes, int) or budget_nodes < 1:
        raise ValueError(f"presupuesto de nodos no válido: {budget_nodes!r} (se espera un entero >= 1)")
    return budget_nodes


def _validar_timeout(timeout_s, cfg: dict):
    if timeout_s is None:
        return cfg["timeout_s"]
    if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)) or not timeout_s > 0 or timeout_s == float("inf"):
        raise ValueError(f"tiempo límite no válido: {timeout_s!r} (se espera un número > 0)")
    return timeout_s


def _validar_accion(a, quien: str):
    if not isinstance(a, dict) or a.get("kind") not in ("move", "switch"):
        return f"{quien}: acción no válida {a!r}"
    if a["kind"] == "move" and not (isinstance(a.get("name"), str) and a["name"]):
        return f"{quien}: movimiento sin nombre {a!r}"
    if a["kind"] == "switch" and (isinstance(a.get("index"), bool) or not isinstance(a.get("index"), int)):
        return f"{quien}: cambio sin índice entero {a!r}"
    return None


def _validar_log(log) -> Optional[str]:
    """Problema del log frente al formato v1, o None si está bien formado."""
    if not isinstance(log, dict):
        return "el log debe ser un objeto"
    spec, acciones = log.get("spec"), log.get("actions")
    if not isinstance(spec, dict):
        return "falta 'spec'"
    for k in ("battle_id", "difficulty", "seed", "user_team", "enemy_team"):
        if k not in spec:
            return f"falta spec.{k}"
    for k in ("user_team", "enemy_team"):
        if not isinstance(spec[k], list) or not spec[k]:
            return f"spec.{k} debe ser una lista no vacía"
    if not isinstance(acciones, list):
        return "'actions' debe ser una lista"
    for i, rec in enumerate(acciones):
        if not isinstance(rec, dict) or not isinstance(rec.get("turn"), int) or isinstance(rec.get("turn"), bool):
            return f"actions[{i}]: falta 'turn' entero"
        for quien in ("user", "enemy"):
            p = _validar_accion(rec.get(quien), f"actions[{i}].{quien}")
            if p:
                return p
    return None


class _SinPresupuesto(Exception):
    """Se agotó el presupuesto de nodos en mitad de un turno."""


def _simular(estado, accion, cuenta: list, presupuesto: int):
    """Clona `estado`, aplica `accion` (el rival responde) y cuenta un nodo.
    None si la acción no es aplicable; lanza _SinPresupuesto si ya no queda presupuesto."""
    if cuenta[0] >= presupuesto:
        raise _SinPresupuesto()
    c = estado.clone()
    try:
        c.apply(accion)
    except ValueError:
        return None
    cuenta[0] += 1
    return c


def _valor_accion(estado, accion, cfg: dict, cuenta: list, presupuesto: int):
    """Valor de jugar `accion` en `estado`: se simula y, si el horizonte es > 1, se continúa con la
    mejor acción a una ronda hasta completar `horizonte` rondas. Determinista."""
    c = _simular(estado, accion, cuenta, presupuesto)
    if c is None:
        return None
    for _ in range(cfg["horizonte"] - 1):
        if c.finished:
            break
        mejor = None
        for a2 in c.legal_actions("user"):
            c2 = _simular(c, a2, cuenta, presupuesto)
            if c2 is None:
                continue
            v2 = _valor(c2, cfg["pesos"])
            if mejor is None or v2 > mejor[0]:
                mejor = (v2, c2)
        if mejor is None:
            break
        c = mejor[1]
    return _valor(c, cfg["pesos"])


def evaluate_log(log: dict, budget_nodes: int = None, perfil: str = "base") -> dict:
    """Evalúa las decisiones del jugador de un log. Determinista para un mismo log, presupuesto y perfil.

    Lanza ValueError si el log, el presupuesto o el perfil no son válidos (nunca devuelve algo a medias).
    """
    cfg = _cargar(perfil)
    budget_nodes = _validar_presupuesto(budget_nodes, cfg)
    problema = _validar_log(log)
    if problema:
        raise ValueError(f"log inválido: {problema}")
    spec = log["spec"]
    try:
        real = Battle(spec["battle_id"], spec["user_team"][0], spec["enemy_team"][0],
                      difficulty=spec["difficulty"], seed=spec["seed"],
                      user_team=spec["user_team"], enemy_team=spec["enemy_team"])
    except (ValueError, KeyError, IndexError, TypeError) as e:
        raise ValueError(f"log inválido: no se pudo reconstruir la partida ({type(e).__name__}: {e})") from e

    cuenta = [0]                           # nodos = rondas simuladas
    partial = False
    decisions = []
    for rec in log["actions"]:
        state = real.clone()
        values: Dict[str, float] = {}
        names: Dict[str, dict] = {}
        interrumpido = False
        try:
            for a in state.legal_actions("user"):
                v = _valor_accion(state, a, cfg, cuenta, budget_nodes)
                if v is None:
                    continue
                k = _key(a)
                values[k] = v
                names[k] = a
        except _SinPresupuesto:
            interrumpido = True
        if interrumpido:
            partial = True                 # turno incompleto: se descarta entero
            break
        chosen = _key(rec["user"])
        if chosen not in values:
            raise ValueError(f"log inválido: turno {rec['turn']}: la acción elegida no se pudo evaluar")
        best_k = max(values, key=lambda k: values[k])
        if values[chosen] >= values[best_k]:
            best_k = chosen                # empate con la mejor: la elegida ya es una de las mejores
        prec = _precision(values[best_k], values[chosen], cfg["valor_rango"])
        decisions.append({
            "turno": rec["turn"],
            "elegida": names[chosen].get("name") or f"cambio a {names[chosen].get('index')}",
            "mejor": names[best_k].get("name") or f"cambio a {names[best_k].get('index')}",
            "precision": round(prec, 2),
            "valor_elegida": round(values[chosen], 3),
            "valor_mejor": round(values[best_k], 3),
        })
        try:
            real.apply(rec["user"], rec["enemy"])
        except (ValueError, KeyError, IndexError) as e:
            raise ValueError(f"log inválido: turno {rec['turn']}: {type(e).__name__}: {e}") from e

    media = round(sum(d["precision"] for d in decisions) / len(decisions), 2) if decisions else None
    claves = [{**d, "motivo": explicar(d, cfg["valor_rango"], cfg["horizonte"])}
              for d in decisions if d["precision"] < cfg["umbral_clave"]]
    return {
        "esquema": ESQUEMA_VERSION,
        "perfil": perfil,
        "horizonte": cfg["horizonte"],
        "precision_media": media,
        "decisiones": len(decisions),
        "turnos_totales": len(log["actions"]),
        "turnos_clave": claves,
        "detalle": decisions,
        "nodos_usados": cuenta[0],
        "presupuesto_nodos": budget_nodes,
        "parcial": partial,
        "alcance": ALCANCE,
    }


def _worker(log, budget, perfil, q):
    try:
        os.nice(_cargar(perfil)["nice"])  # prioridad baja: no compite con la app
    except (AttributeError, OSError, ValueError):   # Windows no tiene os.nice
        pass
    try:
        q.put(("ok", evaluate_log(log, budget, perfil)))
    except ValueError as e:               # entrada inválida: el mensaje ya es claro
        q.put(("error", str(e)))
    except Exception as e:                # cualquier otro fallo: explícito, nunca silencioso
        q.put(("error", f"{type(e).__name__}: {e}"))


def _contexto():
    """fork en Linux/macOS, spawn en Windows. MAESTRO_MP_CONTEXT=spawn|fork fuerza uno (pruebas)."""
    nombre = os.environ.get("MAESTRO_MP_CONTEXT") or ("spawn" if os.name == "nt" else "fork")
    if nombre not in ("fork", "spawn"):
        raise ValueError(f"MAESTRO_MP_CONTEXT no válido: {nombre!r}")
    return mp.get_context(nombre)


def _detener(p):
    if p.is_alive():
        p.terminate()
        p.join(1.0)
    if p.is_alive():
        p.kill()
        p.join(1.0)


def evaluate_sandboxed(log: dict, budget_nodes: int = None, timeout_s: float = None,
                       perfil: str = "base") -> Dict[str, Any]:
    """Ejecuta el análisis en un proceso aislado con tiempo límite.

    Nunca lanza por entrada inválida ni por fallo del análisis: devuelve {"error": "<texto>"}.
    """
    try:
        cfg = _cargar(perfil)
        budget_nodes = _validar_presupuesto(budget_nodes, cfg)
        timeout_s = _validar_timeout(timeout_s, cfg)
        problema = _validar_log(log)
        if problema:
            raise ValueError(f"log inválido: {problema}")
        ctx = _contexto()
    except ValueError as e:
        return {"error": str(e)}

    q = ctx.Queue()
    p = ctx.Process(target=_worker, args=(log, budget_nodes, perfil, q), daemon=True)
    p.start()
    inicio = time.monotonic()
    try:
        while True:
            restante = timeout_s - (time.monotonic() - inicio)
            if restante <= 0:
                return {"error": f"el análisis no terminó en {timeout_s}s; se cancela sin resultado parcial"}
            try:
                status, payload = q.get(timeout=min(0.2, restante))
                break
            except queue.Empty:
                if not p.is_alive():
                    try:   # pudo dejar el resultado justo antes de salir
                        status, payload = q.get(timeout=0.5)
                        break
                    except queue.Empty:
                        return {"error": f"el proceso de análisis terminó sin resultado (código de salida {p.exitcode})"}
    finally:
        _detener(p)
        q.close()
    if status == "error":
        return {"error": payload}
    return payload
