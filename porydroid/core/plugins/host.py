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
        self.inactive = set()      # presentes en disco pero no cargados (desactivados por Gerente-Z)
        self.errors = {}           # id -> error al cargar (un plugin roto no tumba la app)
        self._owned = {}           # id -> (motores, lectores) que registró

    # --- registro -------------------------------------------------------
    def _estado_activos(self):
        """Lee <plugins_dir>/../estado/registro.json (lo escribe Gerente-Z). Devuelve el conjunto de ids
        desactivados; sin archivo, ninguno. Los plugins que no aparecen se cargan."""
        f = Path(self.plugins_dir).parent / "estado" / "registro.json"
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            return {k for k, v in (d.get("plugins") or {}).items() if v.get("activo") is False}
        except (OSError, ValueError, AttributeError):
            return set()

    def discover_and_load(self, enabled=None, strict=False):
        """Descubre y carga plugins. `enabled`: conjunto de ids a cargar (None = todos menos los desactivados
        en el registro de Gerente-Z). strict=True propaga las excepciones de carga (comportamiento antiguo)."""
        if not self.plugins_dir.exists():
            return self
        off = self._estado_activos() if enabled is None else None
        pendientes = {}
        for mf in sorted(self.plugins_dir.glob("*/plugin.json")):
            try:
                m = json.loads(mf.read_text(encoding="utf-8"))
                pid = m["id"]
            except (OSError, ValueError, KeyError) as e:
                self.rejected.append(("manifiesto", str(mf), repr(e)))
                continue
            self.manifests[pid] = m
            if (enabled is not None and pid not in enabled) or (off is not None and pid in off):
                self.inactive.add(pid)
                continue
            pendientes[pid] = (mf.parent, m)
        # Orden por dependencias: un plugin nunca se carga si falta un plugin del que depende.
        progreso = True
        while pendientes and progreso:
            progreso = False
            for pid in sorted(pendientes):
                carpeta, m = pendientes[pid]
                deps = _deps_de(m)
                if all(d in self._mods for d in deps):
                    del pendientes[pid]
                    self._cargar_uno(pid, carpeta, m, strict)
                    progreso = True
        for pid, (carpeta, m) in sorted(pendientes.items()):
            falta = [d for d in _deps_de(m) if d not in self._mods]
            self.errors[pid] = f"dependencias no satisfechas: {falta}"
            self.inactive.add(pid)
        return self

    def _cargar_uno(self, pid, carpeta, m, strict=False):
        eng0, rd0 = set(self.engines), set(self.readers)
        try:
            entry = carpeta / m.get("entry", "plugin.py")
            spec = importlib.util.spec_from_file_location(f"plugin_{pid}", entry)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self._mods[pid] = mod
            if hasattr(mod, "register"):
                mod.register(self)
        except Exception as e:
            self._descartar(pid, eng0, rd0)
            self.errors[pid] = repr(e)
            if strict:
                raise
            return False
        self._owned[pid] = (set(self.engines) - eng0, set(self.readers) - rd0)
        self.errors.pop(pid, None)
        self.inactive.discard(pid)
        return True

    def _descartar(self, pid, eng0, rd0):
        self._mods.pop(pid, None)
        for e in set(self.engines) - eng0:
            self.engines.pop(e, None)
        for r in set(self.readers) - rd0:
            self._quitar_lector(r)

    def _quitar_lector(self, rid):
        self.readers.pop(rid, None)
        q = self._queues.pop(rid, None)
        self._threads.pop(rid, None)
        if q is not None:
            q.put(None)

    def load_plugin(self, plugin_id: str, strict=False):
        """Carga (o recarga) un plugin por id desde plugins_dir. Devuelve True si quedó cargado."""
        carpeta = Path(self.plugins_dir) / plugin_id
        m = json.loads((carpeta / "plugin.json").read_text(encoding="utf-8"))
        if plugin_id in self._mods:
            self.unload_plugin(plugin_id)
        self.manifests[plugin_id] = m
        return self._cargar_uno(plugin_id, carpeta, m, strict)

    def unload_plugin(self, plugin_id: str, forget_manifest=False):
        """Descarga un plugin: quita su módulo, sus motores y sus lectores. No deshace cambios de sys.path
        que el propio plugin haya hecho al cargarse."""
        engines, readers = self._owned.pop(plugin_id, (set(), set()))
        for e in engines:
            self.engines.pop(e, None)
        for r in readers:
            self._quitar_lector(r)
        self._mods.pop(plugin_id, None)
        self.errors.pop(plugin_id, None)
        if forget_manifest:
            self.manifests.pop(plugin_id, None)
            self.inactive.discard(plugin_id)
        else:
            self.inactive.add(plugin_id)

    def module(self, plugin_id: str):
        """Módulo Python del plugin cargado (su API pública: Battle, evaluate_sandboxed, ...)."""
        if plugin_id not in self._mods:
            motivo = "desactivado" if plugin_id in self.inactive else ("con error: " + self.errors[plugin_id]
                     if plugin_id in self.errors else "no cargado")
            raise KeyError(f"plugin no cargado: {plugin_id} ({motivo})")
        return self._mods[plugin_id]

    def has_module(self, plugin_id: str) -> bool:
        return plugin_id in self._mods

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


def _deps_de(manifiesto):
    """Dependencias de PLUGIN de un manifiesto: entradas de `requires` con restricción de texto
    (">=0.2.0"). Las de valor entero (event_schema, log_format) son versiones de contrato, no plugins."""
    return [d for d, v in (manifiesto.get("requires") or {}).items()
            if d != "porydroid" and isinstance(v, str)]
