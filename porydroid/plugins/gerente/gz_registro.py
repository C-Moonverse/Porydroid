"""Gerente-Z — gestor de plugins: registro, instalación/desinstalación desde zip, activación, dependencias,
checklist y archivos de estado.

Disco (todo relativo a la raíz de la app, que es plugins_dir.parent):
  plugins/<id>/            plugins instalados
  paquetes/*.zip           paquetes disponibles (vienen con la app)
  estado/registro.json     {"schema":1,"plugins":{id:{"version","activo"}},"seleccion":[ids]|null}
  estado/CHANGELOG.md      historial legible (se añade al final; nunca se reescribe)
  estado/REGLAS.md         reglas del gestor (para la fusión futura, G6)
El host lee `estado/registro.json` al arrancar: lo que tenga activo=false no se carga."""
import contextlib
import json
import os
import shutil
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

from gz_manifiesto import cumple, parse_version, validar_manifiesto
from gz_paquetes import PaqueteInvalido, extraer, leer_paquete

SCHEMA = 1
SISTEMA = ("gerente",)
CANONICOS = {
    "analisis": ("Analista-Y", "Simulador simple (SE/OUT/THR/CLEAN), análisis individual, team builder, jefes y validación de sets."),
    "ranker": ("Ranker-X", "Análisis competitivo: roles, spreads, cobertura y evaluación con criterio de competitivo."),
    "porybattle": ("PoryBattle", "Motor de combate y su lector."),
    "maestro": ("Maestro-&", "Análisis post-combate de decisiones desde el log."),
}


class GestorError(Exception):
    pass


class DependenciasFaltantes(GestorError):
    """Falta algo para instalar/activar. `faltan`: [{id, restriccion, motivo}]; `ofrecer`: ids instalables desde paquetes."""
    def __init__(self, plugin, faltan, ofrecer):
        self.plugin, self.faltan, self.ofrecer = plugin, faltan, ofrecer
        super().__init__(f"{plugin}: dependencias no satisfechas: " + "; ".join(f"{f['id']} {f['restriccion']} ({f['motivo']})" for f in faltan))


def _ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json_atomico(ruta, datos):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=ruta.parent, prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        os.replace(tmp, ruta)
    except BaseException:
        try: os.unlink(tmp)
        except OSError: pass
        raise


class Gestor:
    def __init__(self, plugins_dir, paquetes_dir=None, estado_dir=None, core_version=None, reloj=_ahora):
        self.plugins_dir = Path(plugins_dir)
        raiz = self.plugins_dir.parent
        self.paquetes_dir = Path(paquetes_dir) if paquetes_dir else raiz / "paquetes"
        self.estado_dir = Path(estado_dir) if estado_dir else raiz / "estado"
        if core_version is None:
            try: core_version = (raiz / "VERSION").read_text(encoding="utf-8").strip()
            except OSError: core_version = "1.0.0"
        self.core_version = core_version
        self._reloj = reloj
        self._lock = threading.RLock()
        self._prof = 0

    @contextlib.contextmanager
    def _bloqueo(self):
        """Exclusión entre hilos (RLock) y entre procesos (archivo estado/.lock con fcntl/msvcrt).
        Es reentrante: solo el nivel más externo toma el candado de archivo. Sin soporte de bloqueo de archivo
        en la plataforma, queda solo el de hilos."""
        with self._lock:
            if self._prof > 0:
                self._prof += 1
                try: yield
                finally: self._prof -= 1
                return
            self.estado_dir.mkdir(parents=True, exist_ok=True)
            fh = open(self.estado_dir / ".lock", "a+b")
            try:
                try:
                    import fcntl
                    fcntl.flock(fh, fcntl.LOCK_EX); desbloquear = lambda: fcntl.flock(fh, fcntl.LOCK_UN)
                except ImportError:
                    try:
                        import msvcrt
                        fh.seek(0); msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
                        desbloquear = lambda: (fh.seek(0), msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1))
                    except ImportError:
                        desbloquear = lambda: None
                self._prof = 1
                try: yield
                finally:
                    self._prof = 0
                    desbloquear()
            finally:
                fh.close()

    # ------------------------------------------------------------- estado en disco
    @property
    def _f_registro(self): return self.estado_dir / "registro.json"

    def _leer(self):
        try:
            d = json.loads(self._f_registro.read_text(encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("plugins"), dict):
                d.setdefault("schema", SCHEMA); d.setdefault("seleccion", None)
                return d
        except (OSError, ValueError):
            pass
        return {"schema": SCHEMA, "plugins": {}, "seleccion": None}

    def _guardar(self, d):
        _json_atomico(self._f_registro, d)

    def _log(self, texto):
        self.estado_dir.mkdir(parents=True, exist_ok=True)
        f = self.estado_dir / "CHANGELOG.md"
        nuevo = not f.exists()
        with open(f, "a", encoding="utf-8") as fh:
            if nuevo:
                fh.write("# Cambios de módulos (Gerente-Z)\n\n")
            fh.write(f"- {self._reloj()} — {texto}\n")

    def escribir_reglas(self):
        """Deja estado/REGLAS.md si no existe (insumo de la fusión futura, G6)."""
        f = self.estado_dir / "REGLAS.md"
        if f.exists():
            return f
        self.estado_dir.mkdir(parents=True, exist_ok=True)
        f.write_text(REGLAS, encoding="utf-8")
        return f

    # ------------------------------------------------------------- descubrimiento
    def _en_disco(self):
        ok, malos = {}, {}
        if self.plugins_dir.exists():
            for mf in sorted(self.plugins_dir.glob("*/plugin.json")):
                try:
                    m = json.loads(mf.read_text(encoding="utf-8"))
                    errs = validar_manifiesto(m)
                    if errs or m.get("id") != mf.parent.name:
                        malos[mf.parent.name] = errs or [f"id {m.get('id')!r} != carpeta {mf.parent.name!r}"]
                    else:
                        ok[m["id"]] = m
                except (OSError, ValueError) as e:
                    malos[mf.parent.name] = [f"manifiesto ilegible: {e}"]
        return ok, malos

    def catalogo(self):
        """({id: {ruta, manifiesto}} con la versión más alta por id, {archivo: [errores]})."""
        cat, malos = {}, {}
        if self.paquetes_dir.exists():
            for z in sorted(self.paquetes_dir.glob("*.zip")):
                try:
                    m, _ = leer_paquete(z)
                except PaqueteInvalido as e:
                    malos[z.name] = e.errores
                    continue
                prev = cat.get(m["id"])
                if prev is None or parse_version(m["version"]) > parse_version(prev["manifiesto"]["version"]):
                    cat[m["id"]] = {"ruta": z, "manifiesto": m}
        return cat, malos

    def reconciliar(self):
        """Alinea el registro con el disco: adopta plugins presentes (activos) y olvida los que ya no están.
        Devuelve la lista de cambios (vacía si no hubo)."""
        with self._bloqueo():
            disco, _ = self._en_disco()
            d, cambios = self._leer(), []
            for pid, m in disco.items():
                if pid not in d["plugins"]:
                    d["plugins"][pid] = {"version": m["version"], "activo": True}
                    cambios.append(f"adoptado {pid} {m['version']}")
                elif d["plugins"][pid].get("version") != m["version"]:
                    d["plugins"][pid]["version"] = m["version"]
                    cambios.append(f"versión de {pid} actualizada a {m['version']}")
            for pid in list(d["plugins"]):
                if pid not in disco:
                    del d["plugins"][pid]
                    cambios.append(f"olvidado {pid} (ya no está en disco)")
            if cambios:
                self._guardar(d)
                self._log("reconciliado: " + "; ".join(cambios))
            return cambios

    # ------------------------------------------------------------- dependencias
    def _revisar_deps(self, manifiesto, instalados, activos, extra=None):
        """Estado de cada requisito de `manifiesto`. instalados: {id: version}; activos: set de ids.
        `extra`: {id: version} de plugins que se van a instalar en el mismo plan (cuentan como presentes)."""
        out = []
        for dep, restr in _reqs_str(manifiesto).items():
            if dep == "porydroid":
                ver, activo = self.core_version, True
            else:
                ver = instalados.get(dep) or (extra or {}).get(dep)
                activo = dep in activos or dep in (extra or {})
            if ver is None:
                est = "falta"
            elif not cumple(ver, restr):
                est = "version"
            elif not activo:
                est = "inactivo"
            else:
                est = "ok"
            out.append({"id": dep, "restriccion": restr, "estado": est, "version_encontrada": ver})
        return out

    def _foto(self):
        disco, malos = self._en_disco()
        d = self._leer()
        inst = {pid: m["version"] for pid, m in disco.items()}
        activos = {pid for pid in disco if d["plugins"].get(pid, {}).get("activo", True)}
        return disco, malos, d, inst, activos

    def _dependientes(self, pid, disco, activos=None):
        return sorted(p for p, m in disco.items()
                      if p != pid and pid in _reqs_str(m) and (activos is None or p in activos))

    # ------------------------------------------------------------- consulta (G2)
    def estado(self, pid, host=None):
        disco, malos, d, inst, activos = self._foto()
        cat, _ = self.catalogo()
        return self._estado(pid, disco, malos, d, inst, activos, cat, host)

    def _estado(self, pid, disco, malos, d, inst, activos, cat, host):
        m = disco.get(pid)
        pk = cat.get(pid)
        nombre, desc = CANONICOS.get(pid, (None, ""))
        nombre = (m or (pk and pk["manifiesto"]) or {}).get("name") or nombre or pid
        flag = d["plugins"].get(pid, {}).get("activo", True) if m else False
        deps = self._revisar_deps(m, inst, activos) if m else (
            self._revisar_deps(pk["manifiesto"], inst, activos) if pk else [])
        deps_ok = all(x["estado"] == "ok" for x in deps)
        efectivo = bool(m) and flag and deps_ok and pid not in malos
        err = None
        if host is not None:
            err = host.errors.get(pid)
            if host.has_module(pid):
                efectivo = True
            elif m and flag:
                efectivo = False
        if pid in malos:
            err = "; ".join(malos[pid])
        if not m:
            txt = "no_instalado"
        elif err:
            txt = "error"
        elif not flag:
            txt = "instalado_inactivo"
        elif not deps_ok:
            txt = "dependencias_faltantes"
        else:
            txt = "activo"
        ver_pk = pk["manifiesto"]["version"] if pk else None
        return {"id": pid, "nombre": nombre, "descripcion": desc,
                "instalado": bool(m), "activo": efectivo, "estado": txt,
                "version": m["version"] if m else None,
                "paquete_disponible": bool(pk), "version_paquete": ver_pk,
                "actualizable": bool(m and ver_pk and parse_version(ver_pk) > parse_version(m["version"])),
                "dependencias": deps, "dependencias_ok": deps_ok,
                "dependientes": self._dependientes(pid, disco),
                "protegido": pid in SISTEMA, "error": err}

    def listar(self, host=None, incluir_sistema=False):
        """Los módulos conocidos (los cuatro canónicos siempre, más cualquier otro presente o empaquetado)."""
        disco, malos, d, inst, activos = self._foto()
        cat, _ = self.catalogo()
        ids = list(CANONICOS) + sorted((set(disco) | set(cat) | set(malos)) - set(CANONICOS) - set(SISTEMA))
        if incluir_sistema:
            ids += [s for s in SISTEMA if s in disco or s in cat]
        return [self._estado(p, disco, malos, d, inst, activos, cat, host) for p in ids]

    # ------------------------------------------------------------- planes (G5)
    def plan_instalacion(self, objetivos):
        """Resuelve qué instalar para dejar `objetivos` satisfechos, en orden (dependencias primero).
        Devuelve {orden:[ids a instalar/actualizar], ya_ok:[ids], problemas:[{id,restriccion,motivo,para}]}."""
        disco, malos, d, inst, activos = self._foto()
        cat, _ = self.catalogo()
        orden, ya, problemas, visitando = [], [], [], []
        previsto = {}   # id -> versión que quedará

        def visita(pid, restr=None, para=None, top=False):
            if pid in previsto:
                if restr and not cumple(previsto[pid], restr):
                    problemas.append({"id": pid, "restriccion": restr, "motivo": f"versión prevista {previsto[pid]} no cumple", "para": para})
                return
            if pid in visitando:
                problemas.append({"id": pid, "restriccion": restr or "", "motivo": "ciclo de dependencias: " + " → ".join(visitando + [pid]), "para": para})
                return
            pk0 = cat.get(pid)
            hay_mas_nuevo = bool(top and pk0 and pid in inst and parse_version(pk0["manifiesto"]["version"]) > parse_version(inst[pid]))
            if pid in inst and (not restr or cumple(inst[pid], restr)) and not hay_mas_nuevo:
                previsto[pid] = inst[pid]
                ya.append(pid)
                # las dependencias de un plugin ya instalado se revisan igualmente
                for dep, r in _reqs_str(disco[pid]).items():
                    if dep != "porydroid":
                        visita(dep, r, pid)
                return
            pk = cat.get(pid)
            if pk is None:
                problemas.append({"id": pid, "restriccion": restr or "", "para": para,
                                  "motivo": "instalado con versión incompatible y sin paquete" if pid in inst else "sin paquete disponible"})
                return
            ver = pk["manifiesto"]["version"]
            if restr and not cumple(ver, restr):
                problemas.append({"id": pid, "restriccion": restr, "para": para, "motivo": f"el paquete trae {ver}, que no cumple"})
                return
            visitando.append(pid)
            for dep, r in _reqs_str(pk["manifiesto"]).items():
                if dep == "porydroid":
                    if not cumple(self.core_version, r):
                        problemas.append({"id": "porydroid", "restriccion": r, "para": pid,
                                          "motivo": f"la app es {self.core_version}"})
                else:
                    visita(dep, r, pid)
            visitando.pop()
            previsto[pid] = ver
            orden.append(pid)

        for o in objetivos:
            visita(o, top=True)
        return {"orden": orden, "ya_ok": ya, "problemas": problemas}

    # ------------------------------------------------------------- acciones (G3, G5)
    def instalar(self, pid, con_dependencias=False, activar=True, host=None):
        """Instala (o actualiza) un plugin desde su paquete. Si falta una dependencia y no se pidió
        `con_dependencias`, lanza DependenciasFaltantes (con lo que se puede ofrecer) y no toca nada."""
        with self._bloqueo():
            if pid in SISTEMA:
                raise GestorError(f"{pid} es parte del sistema y no se instala desde paquete")
            cat, _ = self.catalogo()
            if pid not in cat:
                raise GestorError(f"no hay paquete válido para {pid!r}")
            plan = self.plan_instalacion([pid])
            if plan["problemas"]:
                raise DependenciasFaltantes(pid, [{"id": p["id"], "restriccion": p["restriccion"], "motivo": p["motivo"]}
                                                  for p in plan["problemas"]], [])
            extra = [x for x in plan["orden"] if x != pid]
            if extra and not con_dependencias:
                raise DependenciasFaltantes(pid, [{"id": x, "restriccion": _reqs_str(cat[pid]["manifiesto"]).get(x, ""),
                                                   "motivo": "no instalado"} for x in extra], extra)
            hechos, nuevos = [], []
            previos = set(self._en_disco()[0])
            try:
                for x in plan["orden"]:
                    self._instalar_uno(x, cat[x], activar)
                    hechos.append(x)
                    if x not in previos:
                        nuevos.append(x)
            except BaseException:
                for x in reversed(nuevos):       # deshace lo recién instalado; las actualizaciones no se deshacen
                    shutil.rmtree(self.plugins_dir / x, ignore_errors=True)
                    d = self._leer(); d["plugins"].pop(x, None); self._guardar(d)
                    self._log(f"revertido {x} por fallo en la instalación de {pid}")
                raise
            if host is not None:
                self.sincronizar_host(host)
            return {"instalados": hechos}

    def _instalar_uno(self, pid, pk, activar):
        """Extrae en un directorio temporal, verifica, y lo cambia por el destino. Si algo falla,
        el plugin anterior (si lo había) queda como estaba."""
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        destino = self.plugins_dir / pid
        previo = destino.exists()
        tmp = Path(tempfile.mkdtemp(prefix=".inst_", dir=self.plugins_dir))
        respaldo = None
        try:
            carpeta, m = extraer(pk["ruta"], tmp)
            if m["id"] != pid:
                raise GestorError("el paquete no corresponde al id pedido")
            if previo:
                respaldo = self.plugins_dir / f".bak_{pid}"
                if respaldo.exists():
                    shutil.rmtree(respaldo)
                os.replace(destino, respaldo)
            os.replace(carpeta, destino)
            d = self._leer()
            antes = d["plugins"].get(pid, {})
            d["plugins"][pid] = {"version": m["version"], "activo": bool(activar if not previo else antes.get("activo", activar))}
            self._guardar(d)
        except BaseException:
            if respaldo is not None and respaldo.exists():
                if destino.exists():
                    shutil.rmtree(destino, ignore_errors=True)
                os.replace(respaldo, destino)
            raise
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if respaldo is not None:
            shutil.rmtree(respaldo, ignore_errors=True)
        self._log(f"{'actualizado' if previo else 'instalado'} {pid} {m['version']}")

    def desinstalar(self, pid, cascada=False, host=None):
        """Borra plugins/<pid>/ y su entrada del registro. No toca nada más. Si otros plugins instalados
        dependen de él, lanza GestorError salvo `cascada=True` (los desinstala antes, dependientes primero)."""
        with self._bloqueo():
            if pid in SISTEMA:
                raise GestorError(f"{pid} es parte del sistema y no se puede desinstalar")
            disco, _, d, _, _ = self._foto()
            if pid not in disco:
                raise GestorError(f"{pid} no está instalado")
            orden = self._cierre_dependientes(pid, disco)  # dependientes primero, pid al final
            if len(orden) > 1 and not cascada:
                raise GestorError(f"{pid} es requerido por {orden[:-1]}; usa cascada=True o desinstálalos antes")
            for x in orden:
                if host is not None:
                    host.unload_plugin(x, forget_manifest=True)
                shutil.rmtree(self.plugins_dir / x)
                d = self._leer()
                d["plugins"].pop(x, None)
                if d.get("seleccion") is not None:
                    d["seleccion"] = [s for s in d["seleccion"] if s != x]
                self._guardar(d)
                self._log(f"desinstalado {x}")
            return {"desinstalados": orden}

    def _cierre_dependientes(self, pid, disco):
        orden, visto = [], set()
        def rec(p):
            if p in visto: return
            visto.add(p)
            for q in self._dependientes(p, disco):
                rec(q)
            orden.append(p)
        rec(pid)
        return orden

    def activar(self, pid, host=None):
        with self._bloqueo():
            disco, malos, d, inst, activos = self._foto()
            if pid not in disco:
                raise GestorError(f"{pid} no está instalado")
            deps = self._revisar_deps(disco[pid], inst, activos)
            malas = [x for x in deps if x["estado"] != "ok"]
            if malas:
                cat, _ = self.catalogo()
                raise DependenciasFaltantes(pid, [{"id": x["id"], "restriccion": x["restriccion"], "motivo": x["estado"]} for x in malas],
                                            [x["id"] for x in malas if x["estado"] in ("falta", "inactivo", "version") and (x["id"] in cat or x["id"] in disco)])
            d["plugins"].setdefault(pid, {"version": disco[pid]["version"]})["activo"] = True
            self._guardar(d)
            self._log(f"activado {pid}")
            if host is not None:
                host.load_plugin(pid)
            return self.estado(pid, host)

    def desactivar(self, pid, cascada=False, host=None):
        with self._bloqueo():
            if pid in SISTEMA:
                raise GestorError(f"{pid} es parte del sistema y no se puede desactivar")
            disco, malos, d, inst, activos = self._foto()
            if pid not in disco:
                raise GestorError(f"{pid} no está instalado")
            orden = [x for x in self._cierre_dependientes(pid, disco) if x in activos]
            if len(orden) > 1 and not cascada:
                raise GestorError(f"{pid} es requerido por {orden[:-1]} (activos); usa cascada=True")
            for x in orden:
                d = self._leer()
                d["plugins"].setdefault(x, {"version": disco[x]["version"]})["activo"] = False
                self._guardar(d)
                self._log(f"desactivado {x}")
                if host is not None:
                    host.unload_plugin(x)
            return {"desactivados": orden}

    def sincronizar_host(self, host):
        """Deja el host como dice el registro: carga lo activo y descarga lo demás."""
        disco, malos, d, inst, activos = self._foto()
        for pid in list(host._mods):
            if pid not in disco or pid not in activos:
                host.unload_plugin(pid, forget_manifest=pid not in disco)
        for pid in sorted(activos):
            if not host.has_module(pid) and all(x["estado"] == "ok" for x in self._revisar_deps(disco[pid], inst, activos)):
                host.load_plugin(pid)

    # ------------------------------------------------------------- checklist (G4)
    def checklist(self, host=None):
        """Lista para dibujar el instalador. `seleccionado` = selección guardada; si no hay, lo instalado."""
        d = self._leer()
        sel = d.get("seleccion")
        out = []
        for e in self.listar(host):
            marcado = (e["id"] in sel) if sel is not None else e["instalado"]
            out.append({"id": e["id"], "nombre": e["nombre"], "descripcion": e["descripcion"],
                        "instalado": e["instalado"], "paquete_disponible": e["paquete_disponible"],
                        "version": e["version"] or e["version_paquete"],
                        "requiere": [x["id"] for x in e["dependencias"] if x["id"] != "porydroid"],
                        "seleccionado": bool(marcado), "instalable": e["instalado"] or e["paquete_disponible"]})
        return out

    def plan_seleccion(self, ids):
        """Simula aplicar la selección: qué se agrega por dependencias, qué se instala y qué se desinstala."""
        disco, _, d, inst, activos = self._foto()
        ids = list(dict.fromkeys(ids))
        desconocidos = [i for i in ids if i not in disco and i not in self.catalogo()[0]]
        plan = self.plan_instalacion([i for i in ids if i not in desconocidos])
        agregados = [x for x in plan["orden"] + plan["ya_ok"] if x not in ids and x not in SISTEMA]
        quedan = set(ids) | set(agregados) | set(SISTEMA)
        quitar = [x for x in disco if x not in quedan]
        return {"instalar": [x for x in plan["orden"]], "agregados_por_dependencia": agregados,
                "desinstalar": quitar, "problemas": plan["problemas"] + [{"id": i, "restriccion": "", "motivo": "ni instalado ni empaquetado", "para": None} for i in desconocidos]}

    def aplicar_seleccion(self, ids, host=None):
        """Instala lo marcado (con sus dependencias), desinstala lo desmarcado y guarda la selección.
        Si el plan tiene problemas no cambia nada."""
        with self._bloqueo():
            plan = self.plan_seleccion(ids)
            if plan["problemas"]:
                raise DependenciasFaltantes("selección", [{"id": p["id"], "restriccion": p["restriccion"], "motivo": p["motivo"]} for p in plan["problemas"]], [])
            disco, *_ = self._foto()
            # desinstalar primero (dependientes antes que sus dependencias)
            pend = [x for x in plan["desinstalar"] if x in disco]
            for x in pend:
                if (self.plugins_dir / x).exists():
                    self.desinstalar(x, cascada=True, host=host)
            cat, _ = self.catalogo()
            for x in plan["instalar"]:
                self._instalar_uno(x, cat[x], True)
            quedan = list(dict.fromkeys(list(ids) + plan["agregados_por_dependencia"]))
            d = self._leer()
            d["seleccion"] = sorted(quedan)
            self._guardar(d)
            self._log("selección aplicada: " + ", ".join(sorted(quedan)))
            if host is not None:
                self.sincronizar_host(host)
            return plan


REGLAS = """# Reglas de Gerente-Z (para la fusión futura)

1. Un plugin vive en `plugins/<id>/` con `plugin.json` (id, name, version X.Y.Z, entry, requires, provides) y su punto de entrada.
2. Los paquetes son `.zip` con una única carpeta raíz `<id>/`. Se rechazan rutas absolutas, `..`, enlaces simbólicos,
   más de 5000 archivos, más de 200 MB descomprimidos y ratios de compresión sospechosos.
3. `requires` mapea id → restricción de versión (`>=1.0.0`, `<2`, `==`, `!=`, `^1.2`, varias separadas por coma).
   La clave `porydroid` se compara con la versión de la app; las demás son plugins.
4. Un plugin nunca se activa (ni el host lo carga) con una dependencia ausente, inactiva o de versión incompatible.
5. Instalar es atómico: se extrae a un temporal, se verifica y se cambia de nombre. Si falla, queda lo que había.
6. Desinstalar borra solo `plugins/<id>/` y su entrada del registro; la base no se toca.
   Si otros plugins dependen de él hay que pedir cascada.
7. `gerente` es del sistema: no se instala, desinstala ni desactiva por API.
8. `estado/registro.json` es la fuente del estado (activo/inactivo y selección del checklist); `estado/CHANGELOG.md` solo se añade.
"""


def _reqs_str(manifiesto):
    """Restricciones de versión del manifiesto (texto). Excluye contratos enteros (event_schema, log_format)."""
    return {d: v for d, v in (manifiesto.get("requires") or {}).items() if isinstance(v, str)}
