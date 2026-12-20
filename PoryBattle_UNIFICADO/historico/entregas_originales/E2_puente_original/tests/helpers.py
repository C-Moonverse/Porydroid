import os, sys, time
from pathlib import Path
E2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(E2)); sys.path.insert(0, str(E2 / "vendor"))

class Res:
    def __init__(self): self.ok = 0; self.fallo = 0
    def check(self, nombre, cond, extra=""):
        self.ok += bool(cond); self.fallo += (not cond)
        print(("PASA  " if cond else "FALLA ") + nombre + ((" — " + str(extra)) if (extra and not cond) else ""))
    def fin(self):
        print(f"\nAPROBADAS {self.ok} · FALLOS {self.fallo}"); return 0 if self.fallo == 0 else 1

def pid_vivo(pid):
    """True si el proceso existe y no es zombi."""
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except (FileNotFoundError, ProcessLookupError):
        return False

def esperar_muerte(pid, segundos=5.0):
    t = time.time()
    while time.time() - t < segundos:
        if not pid_vivo(pid): return True
        time.sleep(0.05)
    return not pid_vivo(pid)

def servidores_node():
    """PIDs de procesos 'node ... server.js' de esta entrega (para detectar huérfanos)."""
    out = []
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                cmd = open(f"/proc/{d}/cmdline", "rb").read().decode(errors="ignore").split("\0")
            except OSError:
                continue
            if len(cmd) > 1 and cmd[0].endswith("node") and cmd[1].endswith(str(E2 / "server.js")) and int(d) != os.getpid():
                out.append(int(d))
    return out
