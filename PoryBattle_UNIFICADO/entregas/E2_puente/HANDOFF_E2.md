# HANDOFF E2 → E2b (puente Python ↔ Node)

## Estado
E2 aceptado (63/63 fake, 22/22 ROM). E2b completa dobles, retira `clock` y añade plugin de dobles.

## Cambios E2b
1. **Dobles en el protocolo**: `start(..., double)`, método `apply_turn` / `applyTurn`, cliente `apply_turn(actions)`.
2. **`fake_driver.js`**: simula dobles (2 actives, chooser, targets, resolved, applyTurn).
3. **`clock` retirado**: el conductor ≥1.1 congela el reloj solo. El parámetro se acepta e ignora (compatibilidad). El log ya no lleva `clock`; `replay` no lo exige.
4. **`plugin_rom.run`**: `double: true`, política por elección, eventos v1 (batallador no expresable → `no_mapeado.dobles_batallador`).

## Cómo probar
```bash
cd E2_puente
python3 tests/test_fake.py
TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/simulador-tre \
  PORYBATTLE_DRIVER=/ruta/kit/porybattle_rom/driver.js \
  python3 tests/test_rom.py
```

## Determinismo
Causa del no determinismo entre procesos (hora de pared ~1 s) **cerrada en el conductor ≥1.1**. El puente ya no congela `Date`.
