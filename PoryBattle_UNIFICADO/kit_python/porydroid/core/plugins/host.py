"""
Host de plugins de Porydroid.

Un plugin vive en plugins/<id>/ con:
  plugin.json  -> manifiesto {id, name, version, entry: "plugin.py"}
  plugin.py    -> función register(host) que registra motores y lectores.

Motores: funciones que ejecutan una batalla y publican eventos.
Lectores: objetos con on_event(ev) y stats(); corren en un hilo propio y no bloquean la batalla.
"""
import importlib.util
import json
import queue
import threading
from pathlib import Path

from core.plugins.schema import validate_event

ROOT = Path(__file__).resolve().parent.parent.parent


class PluginHost:
    def __init__(self, plugins_dir: Path = ROOT / "plugins"):
        self.plugins_dir = plugins_dir
        self.manifests = {}
        self.engines = {}
        self.readers = {}
        self._queues = {}
        self._threads = {}
        self.rejected = []
        self._mods = {}

    # --- registro -------------------------------------------------------
    def discover_and_load(self):
        if not self.plugins_dir.exists():
            return self
        for mf in sorted(self.plugins_dir.glob("*/plugin.json")):
            m = json.loads(mf.read_text(encoding="utf-8"))
            self.manifests[m["id"]] = m
            entry = mf.parent / m.get("entry", "plugin.py")
            spec = importlib.util.spec_from_file_location(f"plugin_{m['id']}", entry)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self._mods[m["id"]] = mod
            if hasattr(mod, "register"):
                mod.register(self)
        return self

    def module(self, plugin_id: str):
        """Módulo Python del plugin cargado (su API pública: Battle, evaluate_sandboxed, ...)."""
        if plugin_id not in self._mods:
            raise KeyError(f"plugin no cargado: {plugin_id}")
        return self._mods[plugin_id]

    def register_engine(self, engine_id: str, fn):
        self.engines[engine_id] = fn

    def register_reader(self, reader_id: str, reader):
        self.readers[reader_id] = reader
        q = queue.Queue()
        self._queues[reader_id] = q
        t = threading.Thread(target=self._pump, args=(reader_id, reader, q), daemon=True)
        self._threads[reader_id] = t
        t.start()

    # --- eventos --------------------------------------------------------
    def _pump(self, reader_id, reader, q):
        while True:
            ev = q.get()
            try:
                if ev is None:
                    break
                reader.on_event(ev)
            except Exception as e:  # un lector roto no tumba a los demás
                self.rejected.append((reader_id, repr(e)))
            finally:
                q.task_done()

    def publish(self, ev: dict) -> list:
        """Valida y reparte un evento a todos los lectores. Devuelve errores de validación."""
        errs = validate_event(ev)
        if errs:
            self.rejected.append(("validación", errs))
            return errs
        for q in self._queues.values():
            q.put(ev)
        return []

    def drain(self):
        """Bloquea hasta que todos los lectores hayan procesado lo encolado."""
        for q in self._queues.values():
            q.join()
        return True


_HOST = None


def get_host() -> PluginHost:
    global _HOST
    if _HOST is None:
        _HOST = PluginHost().discover_and_load()
    return _HOST
