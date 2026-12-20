"""Servidor web independiente para la interfaz visual de PoryBattle."""
import json
import mimetypes
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from porybattle_engine import Battle  # noqa: E402


_BATTLES = {}


def _json(handler, status, value):
    raw = json.dumps(value, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)


def _read_json(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    raw = handler.rfile.read(length) if length else b"{}"
    return json.loads(raw.decode("utf-8"))


def _combatant_state(combatant):
    return {
        "name": combatant.name,
        "level": combatant.level,
        "types": combatant.types,
        "hp": combatant.hp,
        "max_hp": combatant.max_hp,
        "hp_pct": round(combatant.hp_pct, 2),
        "moves": [move["name"] for move in combatant.moves],
    }


def _battle_state(battle):
    return {
        "battle_id": battle.id,
        "turn": battle.turn,
        "finished": battle.finished,
        "winner": battle.winner,
        "difficulty": battle.difficulty,
        "seed": battle.seed,
        "user": _combatant_state(battle.user),
        "enemy": _combatant_state(battle.enemy),
        "legal_actions": battle.legal_actions("user"),
        "events": battle.events,
    }


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            battle_id = parse_qs(parsed.query).get("battle_id", [""])[0]
            battle = _BATTLES.get(battle_id)
            if not battle:
                return _json(self, 404, {"error": "batalla no existe"})
            if parsed.path == "/api/battle/state":
                return _json(self, 200, _battle_state(battle))
            if parsed.path == "/api/battle/report":
                return _json(self, 200, {
                    "winner": battle.winner,
                    "turns": battle.turn,
                    "finished": battle.finished,
                    "precision": battle.precision_report(),
                })
            if parsed.path == "/api/battle/log":
                return _json(self, 200, battle.log())
            return _json(self, 404, {"error": "ruta desconocida"})

        target = WEB / "index.html" if parsed.path == "/" else WEB / parsed.path.lstrip("/")
        try:
            target = target.resolve()
            target.relative_to(WEB.resolve())
        except (OSError, ValueError):
            return _json(self, 403, {"error": "ruta no permitida"})
        if not target.is_file():
            return _json(self, 404, {"error": "archivo no encontrado"})
        raw = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(target.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            body = _read_json(self)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return _json(self, 400, {"error": "JSON inválido"})

        if parsed.path == "/api/battle/start":
            battle_id = body.get("battle_id") or "porybattle"
            try:
                battle = Battle(
                    battle_id,
                    body.get("user_set") or {},
                    body.get("enemy_set") or {},
                    difficulty=body.get("difficulty", "normal"),
                    seed=int(body.get("seed", 0)),
                    user_team=body.get("user_team"),
                    enemy_team=body.get("enemy_team"),
                )
            except (ValueError, KeyError, TypeError) as error:
                return _json(self, 400, {"error": str(error)})
            _BATTLES[battle_id] = battle
            return _json(self, 200, _battle_state(battle))

        battle_id = body.get("battle_id", "")
        battle = _BATTLES.get(battle_id)
        if not battle:
            return _json(self, 404, {"error": "batalla no existe"})

        try:
            if parsed.path == "/api/battle/step":
                events = battle.step(body.get("move"))
            elif parsed.path == "/api/battle/autoplay":
                events = battle.autoplay(body.get("policy", "best"))
            else:
                return _json(self, 404, {"error": "ruta desconocida"})
        except (ValueError, RuntimeError) as error:
            return _json(self, 400, {"error": str(error)})
        return _json(self, 200, {"events": events, **_battle_state(battle)})


def create_server(host="0.0.0.0", port=8766):
    return ThreadingHTTPServer((host, port), Handler)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    server = create_server(port=port)
    print(f"PoryBattle UI: http://127.0.0.1:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
