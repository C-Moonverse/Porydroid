# Herramientas de B1 (reproducibilidad)
Requieren el simulador de TRE (simulador-tre-completo.zip) y la ROM; las rutas están escritas para el entorno donde se generaron.
1. `python3 gen_cases.py` → `cases.json` (120 casos de stats, 53 pares de daño).
2. `node run.js stats stats_out.json` y `node run.js dmg dmg_N.json inicio fin 6` (emulador WASM, ~1,6 s por muestra).
3. `python3 analyze.py` → `tests/fixtures/b1_*.json`.
La prueba de entrega (`tests/test_b1_rom.py`) NO necesita la ROM ni el simulador: lee los fixtures.
