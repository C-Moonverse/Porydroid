import sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "porydroid"
sys.path.insert(0, str(R / "plugins" / "ranker")); sys.path.insert(0, str(R))
fallos = 0
try:
    import spreads
    print("PASA spreads importa, roles:", len(spreads.SPREADS))
except Exception as e:
    print("FALLA", e); fallos += 1
ok_readme = (R / "plugins" / "ranker" / "conocimiento" / "README.md").exists()
print("PASA" if ok_readme else "FALLA", "paquete de conocimiento con README (fuentes y fechas)")
fallos += (not ok_readme)
import subprocess
for t_ in ("test_evaluacion.py", "test_evaluacion_tre.py", "test_equipo.py", "test_explicaciones.py", "test_conocimiento.py"):
    r = subprocess.run([sys.executable, str(R.parent / "tests" / t_)], capture_output=True, text=True)
    print("PASA" if r.returncode == 0 else "FALLA", "(tests/%s)" % t_)
    if r.returncode: print(r.stdout[-800:] + r.stderr[-800:])
    fallos += (r.returncode != 0)
print("R1-R5 con pruebas; pendientes en HANDOFF_ranker.md")
sys.exit(1 if fallos else 0)
