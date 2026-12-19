"""Regenera tests/fixtures/resultado_v1.json a partir de tests/fixtures/log_ejemplo_v1.json.

NO forma parte de la suite. Se ejecuta a mano SOLO cuando cambia el contrato (MAJOR) o cuando
el motor de PoryBattle cambia valores y se acepta el nuevo ejemplo. Rechaza guardar un resultado
que no cumpla el esquema.   Uso: python3 tests/generar_fixtures.py
"""
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
from maestro_analysis import evaluate_log  # noqa: E402
from esquema import validar_resultado  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"
log = json.loads((FIX / "log_ejemplo_v1.json").read_text(encoding="utf-8"))
r = evaluate_log(log, 5000, "base")
problemas = validar_resultado(r)
if problemas:
    sys.exit("el resultado no cumple el esquema: " + "; ".join(problemas))
(FIX / "resultado_v1.json").write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("escrito", FIX / "resultado_v1.json")
