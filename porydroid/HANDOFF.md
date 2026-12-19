# HANDOFF — Porydroid (Pokédex / Ranker TRE)  ·  LEER ESTO Y NADA MÁS ANTES DE EMPEZAR

Todo lo de abajo ya está comprobado. **No re-audites archivos, datos ni rutas.** El historial largo está en `docs/HANDOFF_HISTORICO.md`: no lo leas salvo que una tarea de aquí lo cite.

## 0. Reglas
1. **Haz solo las tareas de la sección 2, en ese orden.** Si algo que necesitas hacer no está listado: **pregunta al usuario antes**. Eso incluye borrar/mover archivos, cambiar datos de especies/movimientos/objetos, inventar nombres, o tocar rutas no listadas.
2. Fuente de datos: capturas del juego > `formas_usuario_pokemon_data.json` > documento CAMBIOS_* > TREGuia (`data/tre/oleada*`) > legacy. Nunca inventes datos de juego; lo que no exista se deja sin mapear y se reporta.
3. Lo que ve el usuario va en **español**; las claves internas (tipos, habilidades, movimientos del motor) pueden ir en inglés.
4. Antes de crear algo nuevo, comprueba si existe en la sección 1.

## 1. Estado: qué ya está hecho (no tocar)
- **Datos cerrados.** Jefes: 211 combates / 1077 Pokémon resueltos. Dataset limpio: `data/tre/jefes/jefes_hard_limpios.json` (campos: `especie`, `forma_index`, `nombre`, `habilidad`, `objeto`, `movimientos`, `origen`). Únicos avisos: Dragón Sagrado, Shibirefugu y Missingno (Fakemon sin registro en TREGuia; correcto así).
- **Store único** `core/tre_store.py`: especies/formas (`resolve_form`, `form_card`, `dex_payload`), movimientos (tipos ROM + cambios Hackrom), aprendibles, habilidades con descripción (315/315), `evolution_lines`, `obtain`, adaptadores `moves_catalog`, `learnset_detailed`, `search_names`, `abilities_catalog`.
- **Rutas ya migradas al store** (no volver a tocar): `/api/dex` (incl. `detail`), `/api/pokedex_entry`, `/api/search`, `/api/learnset`, `/api/moves`, `/api/move`, `/api/abilities_catalog`, `/api/tre/*`, `/api/showdown/export|import`. Rutas que no son datos de juego y se quedan: `/api/health`, `/api/types`, `/api/sprite_index`, `/api/item_icon_map`, `/api/seasons`, `/api/battles`.
- **Showdown** (`core/showdown.py` + `data/tre/showdown/showdown_tables.json`, generado por `tools/build_showdown_tables.py`, validado contra `showdown_dump.json` = `@pkmn/dex` 0.11.2): objetos 333/363, especies 1025/1068, naturalezas 25/25, formas 198, "Hachazo Pétreo"=Stone Axe. Export/import funcionan ida y vuelta.
- Ranker en pestaña propia (`web/index.html`, `v-ranker`); JS viejo eliminado.
- **T1 hecha:** `/api/abilities` y `/api/ability_dex` leen del store (`source:"store_tre"`; fallback `legacy_dex_json` solo si la especie no está en TREGuia). `tre_store.ability_users()` nuevo. `abilities_catalog` y `_ability_en` aplican `TRE_TEXT_FIXES` (Francotirador→Sniper, Nebulogénesis→Misty Surge).
- **T2 hecha:** `export_set` acepta `form_index` (+ `species` base o `especie`) vía `showdown.species_en_by_index`; sin `form_index` no cambia. `habilidad` como lista → exporta la primera y devuelve `warnings`. `import_set` devuelve además `species_base` y `form_index` (reenviables a `export_set`). Jefes: species 147→136 (todo lo que queda es fakemon/hack), item 41, ability 2 (Ultimate Armor). Ida y vuelta 941/941 sin fallos. Corrige 9 casos con forma equivocada (Deoxys, Kyurem, Lycanroc, Darmanitan).
- **T3 hecha (con OK del usuario):** `build_showdown_tables.py` ahora mapea Pikachu/Eevee "Compañero"→`-Starter` (CONFIRMADAS) y Arceus/Silvally por tipo (regla `TYPED`, sufijo = tipo único de la forma). Tablas: forms 198→234; sin mapear (a propósito, no existen en Showdown; no traducirlos, solo añadir si el usuario da los nombres en `MANUAL_ITEMS`/`CONFIRMADAS`): 30 objetos, 43 especies, 379 formas, 9 habilidades.

## 1b. Hecho en esta sesión
- **T4 parcial (aprobada por el usuario):** retirados `learnsets_compact.json`, `pokedex_es.json`, `move_learners.json` y dos `_tmp_*.txt` (movidos a `_legacy_T4/`, con README). Retiradas las definiciones muertas `get_pokedex_es()` y `get_move_learners()`. Verificado: 44 rutas, verify_dex 41/41 y 5/5, audit 0 pendientes, smoke 200.
- **T4 completada (permiso del usuario: borrar o extraer legacy):**
  - Retirado el Ranker legacy: rutas `/api/rank_mon` y `/api/rank_team` y `core/ranker.py`. Extraído a `extraidos/LEGACY_ranker_T4b.zip` (incluye los bloques de ruta). La UI no los llamaba.
  - Extraído a `extraidos/LEGACY_archivos_T4.zip` todo `_legacy_T4/` (learnsets_compact.json, pokedex_es.json, move_learners.json, dos `_tmp_*.txt`).
  - Rutas: 44 → 42. Verificado: compilación, verify_dex 41/41 y 5/5, audit 0 pendientes, smoke 200 en Dex, ficha, tre/mon, health, seasons, showdown; rank_mon devuelve 404.
- **T4 conservado con motivo (no retirar hasta migrar sus campos):**
  - `get_tre_dex` y `get_pbs_norm` en `/api/pokedex_entry`: aportan peso, altura, generación, región de aparición y objeto de captura, que la UI muestra. TREGuia debe tener esos campos antes de migrar; comprobarlo.
  - `get_showdown_ls`: fallback de aprendibles en otra ruta.
  - `get_abilities_es` y `get_moves_es`: textos de respaldo en la ficha.
  - `DataLoader` y `dex.json`: `/api/seasons`, `/api/battles` y respaldo de `core/api.py`.
- **T4 pendiente:** migrar los campos de peso/altura/generación/región/captura a TREGuia y luego retirar `pbs_norm`/`tre_dex`.
- **Antes (ya no pendiente de decisión):** (a) [resuelto: retirado] (b) Lectores vivos con respaldo legacy: `get_tre_dex`, `get_pbs_norm` (en `/api/pokedex_entry`), `get_showdown_ls`, `get_abilities_es`, `get_moves_es`, `DataLoader` en `/api/seasons` y `/api/battles`, `core/api.py:117`. (c) `dex.json` como respaldo.

## 1c. Sesión final de T5
- Verificación automática: ver `T5_resultados.md` (verify_dex, audit_bosses, Salamence y rutas: pasan).
- Empaquetado corregido: `buildozer.spec` ya no usa `include_patterns` (dejaba fuera `webapp.py` y `android_launcher.py`). Ahora usa `exclude_dirs`.
- Workflow `.github/workflows/build-apk.yml` simplificado: un solo paso con `kivy/buildozer android debug`, sin `continue-on-error`. Pendiente de prueba real.
- Build APK no comprobado en este entorno.

## 2. TAREAS (en orden)
### T4 — Limpieza de legacy  [parcial: ver 1b; resto pendiente de decisión]
- Tras T1, lista (con `grep`) qué código aún lee `dex.json`, `pokedex_es*.json`, `moves_es.json`, `abilities_es.json`, `showdown_learnsets_compact.json`, `move_learners.json`, `tre_dex_index.json`, `learnsets_compact.json` y `data/_tmp_*.txt`. **Preséntale la lista al usuario y espera su OK antes de mover o borrar nada.** (`abilities_es.json` sigue siendo fuente de descripciones en `tre_store.ability_description`: no se borra.)

### T5 — Verificación en dispositivo  [solo el usuario; tú le dejas la lista]
No hay navegador en el entorno. Entrega al usuario este checklist y no marques nada como probado: pestaña Ranker (cargar especie, movimientos, validar, analizar), Dex (forma Mega/regional, Salamence debe mostrar 95/135/80/110/80/100), Jefes (temporada → equipo), PDF de un análisis real, exportar/importar Showdown. El build del APK es aparte y no es tuyo.

## 3. Comandos (las únicas comprobaciones que necesitas)
```bash
cd metagame_tre
python3 tools/verify_dex.py      # esperado: 41/41 y 5/5
python3 tools/audit_bosses.py    # esperado: 0 pendientes en las 4 líneas
python3 webapp.py 8800 &         # luego: curl localhost:8800/api/dex?name=Salamence
grep -c "if path ==" webapp.py   # esperado: 44 (si baja, borraste rutas)
```
## 4. Trampas (ya costaron tiempo)
- **`norm()` borra `&`, `-` y puntuación**: "Salamence-&" y "Salamence" colisionan. Para formas hack compara por texto exacto, no por `norm()`. (Ya corregido en `resolve_form`; no lo repitas en código nuevo.)
- **Editar `webapp.py`**: acota siempre cada bloque al siguiente `if path ==` del mismo nivel. Un reemplazo mal acotado ya borró rutas una vez.
- `moves_tre.json` campo `type` está mal: el store usa `ROM_TYPES[type_raw-1]`.
- `/mnt/project` no existe en este entorno: `tools/build_items.py` y el documento CAMBIOS_* no se pueden leer; pasa la ruta como argumento si el usuario la da.
- Los CSV de `data/tre/showdown/` son de PokeAPI (descarga desde `raw.githubusercontent.com` sí funciona; npm también).
- Los archivos que envíes al usuario: máx. 30 MiB por archivo. El proyecto completo pesa ~33 MiB: divídelo con `zip -s 14m` y excluye `__pycache__`.

## 5. Cierre de la sesión
Al terminar, actualiza solo la sección 1 de este archivo (mueve la tarea hecha de la sección 2 a la 1, una línea) y entrega el zip dividido + este HANDOFF.md suelto. Sin recapitular pasos.
