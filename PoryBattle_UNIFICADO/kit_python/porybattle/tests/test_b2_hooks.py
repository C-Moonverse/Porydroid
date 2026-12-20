"""B2: lo que el motor no simula se RECHAZA con UnsupportedFeature, nunca se ignora. python3 tests/test_b2_hooks.py"""
import copy
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
import _bootstrap  # noqa: F401
import porybattle_engine as PE
from porybattle_engine import Battle, UnsupportedFeature
import plugin as P

U = {"species": "Garchomp", "level": 100, "ability": "Piel Tosca", "nature": "Firme",
     "moves": ["Terremoto", "Garra dragón", "Danza Espada", "Protección"], "evs": {"atk": 252, "spe": 252}, "ivs": {}}
E = {"species": "Blastoise", "level": 100, "ability": "Torrente", "nature": "Osada",
     "moves": ["Hidropulso", "Rayo hielo", "Refugio", "Descanso"], "evs": {"hp": 252, "spa": 252}, "ivs": {}}
SOLO_ESTADO = dict(E, moves=["Refugio", "Descanso", "Protección"])
res = []
def ok(name, cond):
    print("PASA " if cond else "FALLA", name); res.append(bool(cond))

def snap(b):
    return (b.turn, [m.hp for m in b.user_team], [m.hp for m in b.enemy_team], b.user_idx, b.enemy_idx,
            len(b.events), len(b.actions), b._rng.getstate(), b.finished)

def rechaza(b, ua, ea=None, exc=UnsupportedFeature):
    antes = snap(b)
    try:
        b.apply(ua, ea)
    except exc as e:
        return e, snap(b) == antes
    except Exception as e:  # excepción de otro tipo
        return e, False
    return None, False

# --- jerarquía y datos del error ---
e = UnsupportedFeature("clima", "x", weather="lluvia")
ok("UnsupportedFeature es ValueError (los llamadores actuales siguen capturándola) y trae feature/detail/ctx",
   isinstance(e, ValueError) and e.feature == "clima" and e.ctx == {"weather": "lluvia"} and "no soportado [clima]" in str(e))

# --- objetos de combate como acción ---
b = Battle("b2-item", U, E, seed=1)
err, intacto = rechaza(b, {"kind": "item", "name": "Poción"})
ok("acción 'item' del usuario: rechazada con feature objetos_de_combate y sin cambiar el estado", err is not None and err.feature == "objetos_de_combate" and intacto)
err, intacto = rechaza(b, {"kind": "move", "name": "Terremoto"}, {"kind": "item", "name": "Poción"})
ok("acción 'item' del rival: rechazada y sin cambiar el estado", err is not None and err.feature == "objetos_de_combate" and intacto)
err, intacto = rechaza(b, {"kind": "huir"}, exc=ValueError)
ok("tipo de acción desconocido: ValueError (antes se ignoraba en silencio) y sin cambiar el estado", isinstance(err, ValueError) and not isinstance(err, UnsupportedFeature) and intacto)

# --- movimientos de estado ---
err, intacto = rechaza(b, {"kind": "move", "name": "Danza Espada"})
ok("movimiento de estado del usuario: rechazado (antes hacía 0 de daño en silencio) y sin cambiar el estado",
   err is not None and err.feature == "movimientos_de_estado" and err.ctx["move"] == "Danza Espada" and intacto)
err, intacto = rechaza(b, {"kind": "move", "name": "Terremoto"}, {"kind": "move", "name": "Refugio"})
ok("movimiento de estado del rival: rechazado y sin cambiar el estado", err is not None and err.feature == "movimientos_de_estado" and intacto)
b.user.moves.append({"name": "Raro", "type": "Normal", "category": "physical", "power": 0, "accuracy": 100})
err, intacto = rechaza(b, {"kind": "move", "name": "Raro"})
ok("movimiento físico sin potencia fija: rechazado con feature movimientos_sin_potencia_fija", err is not None and err.feature == "movimientos_sin_potencia_fija" and intacto)
b.user.moves.pop()
ok("move_unsupported_reason: daño con potencia -> None; estado y potencia 0 -> motivo",
   PE.move_unsupported_reason({"category": "special", "power": 90}) is None
   and PE.move_unsupported_reason({"category": "status", "power": 0})
   and PE.move_unsupported_reason({"category": "physical", "power": None}))

# --- legal_actions y unsupported_actions ---
la = [a["name"] for a in b.legal_actions("user") if a["kind"] == "move"]
ua_ = b.unsupported_actions("user")
ok("legal_actions solo ofrece movimientos de daño", set(la) == {m["name"] for m in b.user.moves if m["category"] != "status"} and len(la) == 2)
ok("unsupported_actions lista los de estado con motivo y la acción item",
   {a["name"] for a in ua_ if a["kind"] == "move"} == {"Danza Espada", "Protección"} and any(a["kind"] == "item" for a in ua_) and all(a["reason"] for a in ua_))
ok("toda acción de legal_actions se acepta en apply (ninguna legal es rechazada)", all(Battle("b2-l", U, E, seed=1).apply(a) is not None for a in b.legal_actions("user")))
ok("ninguna acción de unsupported_actions (tipo move) se acepta en apply",
   all(rechaza(Battle("b2-u", U, E, seed=1), {"kind": "move", "name": a["name"]})[0] is not None for a in ua_ if a["kind"] == "move"))

# --- construcción ---
try:
    Battle("b2-solo-estado", U, SOLO_ESTADO)
    sin = None
except UnsupportedFeature as e:
    sin = e
ok("un Pokémon sin ningún movimiento simulable se rechaza al crear la batalla", sin is not None and sin.feature == "movimientos_de_estado")
for kw, feat in (({"weather": "lluvia"}, "clima"), ({"terrain": "eléctrico"}, "terreno")):
    try:
        Battle("b2-c", U, E, **kw); r = None
    except UnsupportedFeature as e:
        r = e.feature
    ok(f"constructor con {list(kw)[0]}= se rechaza ({feat})", r == feat)
ok("constructor sin clima ni terreno sigue funcionando", Battle("b2-n", U, E, weather=None, terrain=None).turn == 0)

# --- hooks explícitos ---
b = Battle("b2-h", U, E, seed=1)
casos = [(lambda: b.use_item("user", "Poción"), "objetos_de_combate"), (lambda: b.set_status("enemy", "quemado"), "estados"),
         (lambda: b.set_weather("lluvia"), "clima"), (lambda: b.set_terrain("herboso"), "terreno")]
resu = []
for f, feat in casos:
    antes = snap(b)
    try:
        f(); resu.append(False)
    except UnsupportedFeature as e:
        resu.append(e.feature == feat and snap(b) == antes)
ok("hooks use_item / set_status / set_weather / set_terrain rechazan con su feature y no tocan el estado", all(resu) and len(resu) == 4)

# --- objetos equipados y habilidades: declarados, no ignorados en silencio ---
Ui = dict(U, item="Restos")
bi = Battle("b2-i", Ui, E, seed=1)
ok("objeto equipado: por defecto se acepta y se declara en unsupported_in_sets()", bi.unsupported_in_sets() == [{"side": "user", "species": "Garchomp", "item": "Restos"}])
try:
    Battle("b2-s", Ui, E, strict_sets=True); r = None
except UnsupportedFeature as e:
    r = e
ok("strict_sets=True rechaza objetos equipados", r is not None and r.feature == "objetos_equipados" and r.ctx["item"] == "Restos")
ok("sin objetos, unsupported_in_sets() está vacío", Battle("b2-v", U, E).unsupported_in_sets() == [])
cap = Battle.capabilities()
ok("capabilities(): daño y cambios soportados; objetos, estados, clima, terreno y habilidades no",
   cap["movimientos_de_daño"]["supported"] and cap["cambios"]["supported"] and not any(cap[k]["supported"] for k in
   ("movimientos_de_estado", "objetos_de_combate", "objetos_equipados", "estados", "clima", "terreno", "habilidades")))
cap["clima"]["supported"] = True
ok("capabilities() devuelve una copia (no se puede alterar la tabla del motor)", PE.CAPABILITIES["clima"]["supported"] is False)

# --- rechazos que antes dejaban el estado a medias ---
b = Battle("b2-r", U, E, seed=1)
err, intacto = rechaza(b, {"kind": "move", "name": "Inexistente"}, exc=ValueError)
ok("movimiento inexistente: ValueError y el turno NO avanza (antes avanzaba)", isinstance(err, ValueError) and intacto)
b2 = Battle("b2-r2", U, E, seed=1, user_team=[U, U], enemy_team=[E])
err, intacto = rechaza(b2, {"kind": "switch", "index": 1}, {"kind": "move", "name": "Refugio"})
ok("cambio válido del usuario + movimiento rival rechazado: no queda el cambio a medias", err is not None and intacto and b2.user_idx == 0)
err, intacto = rechaza(b, {"kind": "switch", "index": 0}, exc=ValueError)
ok("cambio al propio activo: ValueError y sin cambiar el estado", isinstance(err, ValueError) and intacto)

# --- la IA y autoplay nunca eligen lo no soportado; log reproducible ---
bb = Battle("b2-ia", U, E, seed=3)
try:
    bb.autoplay("best"); bb2_ = Battle("b2-ia2", U, E, seed=3); bb2_.autoplay("first"); fin = bb.finished and bb2_.finished
except Exception as ex:
    fin = False
ok("autoplay (best y first) y la IA rival terminan sin tocar movimientos de estado", fin)
ok("replay del log reproduce el resultado", PE.replay(bb.log()).winner == bb.winner)
mala = copy.deepcopy(bb.log()); mala["actions"][0]["user"] = {"kind": "move", "name": "Danza Espada"}
try:
    PE.replay(mala); r = None
except UnsupportedFeature as e:
    r = e.feature
ok("replay de un log con una acción no soportada lanza UnsupportedFeature", r == "movimientos_de_estado")
fac = Battle("b2-f", U, E, difficulty="facil", seed=5); fac.autoplay("best")
ok("dificultad fácil (segundo mejor movimiento) tampoco elige movimientos de estado", fac.finished)

# --- plugin ---
eventos = []
out = P.run({"battle_id": "b2-p", "user_set": Ui, "enemy_set": E, "seed": 1}, eventos.append)
ok("plugin.run devuelve 'no_simulado' con los objetos equipados", out.get("no_simulado") == [{"side": "user", "species": "Garchomp", "item": "Restos"}])
try:
    P.run({"battle_id": "b2-pw", "user_set": U, "enemy_set": E, "weather": "lluvia"}, eventos.append); r = None
except UnsupportedFeature as e:
    r = e.feature
ok("plugin.run con weather lo rechaza en vez de ignorarlo", r == "clima")

print(f"\n{sum(res)}/{len(res)} OK")
sys.exit(0 if all(res) else 1)
