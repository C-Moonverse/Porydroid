# Interfaces entre paquetes

Cada paquete se desarrolla, prueba y versiona por separado. Solo se comunican por estas interfaces.
Cambiar una interfaz exige subir `contratos/compat.json` y reejecutar `integracion/test_integracion.py`.

## Porydroid 1.0.0 (núcleo, host, UI y servidor)
- `core.tre_store`: `move(nombre)`, `form_card(nombre)`, `norm(texto)`, `TYPE_EN`, `validate_moves(...)`.
- `core.type_chart`: `effectiveness(atk, def1, def2=None)`, `normalize_type(t)` (claves en inglés).
- `core.set_contract`: `validate(set)`, `_natures()`. Formato de set: `{species, form, level, item, ability, nature, moves[4], evs{hp..spe}, ivs{hp..spe}}`.
- `core.plugins.host`: `PluginHost(plugins_dir)`, `discover_and_load()`, `module(plugin_id)`, `publish(evento)`, `register_engine`, `register_reader`.
- `core.plugins.schema`: `EVENT_TYPES`, `validate_event(ev)` (esquema de eventos v1).
- Servidor: `/api/battle/start|step|autoplay|log|report`, `/api/maestro/analyze`, `/api/plugins`.
- Carga de plugins: `plugins/<id>/plugin.json` + `plugin.py`, expuesto como `host.module(id)`.

## PoryBattle 0.3.0 (motor)
- Módulo `porybattle_engine`:
  - `Battle(battle_id, user_set, enemy_set, difficulty, seed, user_team, enemy_team)`.
  - `legal_actions(side)`, `apply(user_action, enemy_action=None)`, `autoplay(policy)`, `clone()`, `log()`.
  - Acciones: `{"kind":"move","name":...}` o `{"kind":"switch","index":i}`.
  - `replay(log)`, `position_value(battle)` en [-1, 1].
- Plugin: `run(battle_input, publish)`; `register(host)` registra `porybattle`, `porybattle_rom` y el lector `analitica`.
- Motor ROM: `run_rom_engine(battle_input, publish)` usa Node/WASM y requiere `TRE_ROM`, `TRE_SIM` y el conductor
  `vendor/porybattle_rom/driver.js`. `PORYBATTLE_DRIVER` permite indicar otro conductor.
- Extensiones Node opcionales: `node_extensions/{block_exp,evs_over_510,fast_mode,ai_policy,snapshot}.js`.
- Formato de log (v1): `{"spec": {battle_id, difficulty, seed, user_team, enemy_team}, "actions": [{turn, user, enemy}]}`.

## Maestro-& 0.2.0 (análisis post-combate)
- `evaluate_log(log, budget_nodes=None)` y `evaluate_sandboxed(log, budget_nodes=None, timeout_s=None)`.
- Resultado: `{precision_media, decisiones, turnos_clave[], detalle[], nodos_usados, parcial, alcance}`.
- Parámetros: `config.json` + `perfiles/<nombre>.json` (`perfil.cargar(nombre)`).
- `calibrar.medir(logs, perfil)`: mide la distribución de precisión. No entrena pesos.
- Solo consume el log: nunca accede a la partida en curso.
