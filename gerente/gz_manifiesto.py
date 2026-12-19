"""Gerente-Z — versiones y validación de manifiestos (plugin.json). Solo biblioteca estándar."""
import re

ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,31}$")
VER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def parse_version(v):
    """'1.2.3' -> (1,2,3). Acepta '1.2' como (1,2,0). Lanza ValueError si no es numérica."""
    if not isinstance(v, str):
        raise ValueError(f"versión no es texto: {v!r}")
    parts = v.strip().split(".")
    if not 2 <= len(parts) <= 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"versión inválida: {v!r}")
    nums = [int(p) for p in parts] + [0] * (3 - len(parts))
    return tuple(nums)


_OPS = (">=", "<=", "==", "!=", ">", "<", "^")


def _un_requisito(req, version):
    req = req.strip()
    for op in _OPS:
        if req.startswith(op):
            lim = parse_version(req[len(op):])
            break
    else:
        op, lim = "==", parse_version(req)
    if op == ">=": return version >= lim
    if op == "<=": return version <= lim
    if op == ">": return version > lim
    if op == "<": return version < lim
    if op == "==": return version == lim
    if op == "!=": return version != lim
    return lim <= version < (lim[0] + 1, 0, 0)  # '^': compatible = misma MAJOR


def cumple(version, restriccion):
    """¿`version` cumple la restricción? Varias separadas por coma: '>=1.0.0,<2.0.0'. Vacía = cualquiera."""
    v = parse_version(version)
    if not restriccion or not str(restriccion).strip():
        return True
    return all(_un_requisito(r, v) for r in str(restriccion).split(",") if r.strip())


def validar_manifiesto(m):
    """Lista de errores (vacía = válido). No toca disco."""
    errs = []
    if not isinstance(m, dict):
        return ["el manifiesto no es un objeto JSON"]
    pid = m.get("id")
    if not isinstance(pid, str) or not ID_RE.match(pid):
        errs.append(f"id inválido: {pid!r} (minúsculas, dígitos y _; 2–32 caracteres)")
    if not isinstance(m.get("name"), str) or not m.get("name", "").strip():
        errs.append("falta name")
    try:
        parse_version(m.get("version"))
        if not VER_RE.match(m.get("version")):
            errs.append(f"version debe ser X.Y.Z: {m.get('version')!r}")
    except ValueError as e:
        errs.append(str(e))
    entry = m.get("entry", "plugin.py")
    if (not isinstance(entry, str) or entry.startswith(("/", "\\")) or ".." in entry.replace("\\", "/").split("/")
            or not entry.endswith(".py")):
        errs.append(f"entry inválido: {entry!r}")
    req = m.get("requires", {})
    if not isinstance(req, dict):
        errs.append("requires debe ser un objeto {id: restricción}")
    else:
        for k, r in req.items():
            if not isinstance(k, str) or not isinstance(r, str):
                errs.append(f"requires mal formado: {k!r}: {r!r}"); continue
            try:
                cumple("1.0.0", r)
            except ValueError as e:
                errs.append(f"requires[{k}] restricción inválida: {e}")
    prov = m.get("provides", [])
    if not isinstance(prov, list) or not all(isinstance(x, str) for x in prov):
        errs.append("provides debe ser una lista de textos")
    return errs
