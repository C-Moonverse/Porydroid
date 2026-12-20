# PoryBattle — paquete final (2026-12-17)
Todo lo desarrollado para el plugin PoryBattle de Porydroid (modo batalla de Pokémon TRE): motor, módulos de las instancias, datos, decisiones, historial y pruebas. **La ROM no va incluida** (ver `rom/LEEME_ROM.md`).

## Qué es PoryBattle, en dos líneas
Plugin para Porydroid que permite jugar el combate de TRE por turnos contra la IA de la propia ROM, con equipo propio y rival elegible. **La ROM es el motor**: el daño, la IA, las habilidades y los objetos equipados los resuelve el juego dentro de un emulador (mGBA en WebAssembly); PoryBattle traduce acciones a teclas y lee la RAM. El motor Python de reglas (`kit_python/porybattle`) queda como respaldo y referencia.

## Lee en este orden
1. `01_ESTADO_Y_PENDIENTES.md` — qué está hecho, qué se verificó, defectos conocidos, qué falta.
2. `02_DECISIONES.md` — decisiones del dueño del proyecto y de arquitectura.
3. `docs/CONTEXTO.md` — hechos medidos del emulador y de la RAM (**empieza por «Correcciones posteriores»**).
4. `03_HISTORIAL_HANDOFF.md` — historia técnica por bloques (B1–B3), errores cometidos y cómo se corrigieron.

## Mapa de carpetas
| Carpeta | Contenido |
|---|---|
| `kit/porybattle_rom/` | **Conductor de turnos sobre la ROM** (individual y dobles), README, pruebas. El motor principal. |
| `kit/simulador-tre/` | Emulador WASM + puente en C + catálogos extraídos de la ROM (obra de un tercero, sin ROM). |
| `kit/tools/` | Utilidades: capturas PNG, volcado y búsqueda en RAM, texto de Pokémon. |
| `kit/equipo_final_sav.json` | Equipo de ejemplo (6 de nivel 150), corregido por E3. |
| `kit/tre-es31-hallazgos-verificados.md` | Direcciones y tablas de la ROM verificadas por el autor del simulador. |
| `kit_python/porybattle/` | Motor Python de respaldo (versión 0.2.0 + B1 contra la ROM + B2 hooks de «no soportado»). |
| `kit_python/{porydroid,contratos,planes}` | Kit base original: Porydroid, contratos de interfaz, planes. |
| `entregas/E1_texto` | Captura del texto de batalla (individual y dobles). |
| `entregas/E2_puente` | Puente Python↔Node (JSON-lines), cliente Python y adaptador del plugin; dobles incluidos. |
| `entregas/E3_sav_formatos` | Lector de `.sav` (`savtool`) y validador de formatos. |
| `entregas/A_datos` | Listas de obtención/spoilers, 4 dificultades + subformatos, informe OHKO, política de EVs y EXP. |
| `entregas/B_eventos` | Esquema de eventos v1.1 (aditivo) y mapeo desde el conductor. |
| `entregas/C_objetos` | Objetos equipados, mochila siempre bloqueada, contrato de velocidad (stub). |
| `entregas/integracion` | Movimiento del rival por RAM y bloqueo de EXP por RAM (**con un defecto, ver estado**). |
| `docs/` | Contexto, skills, encargos de cada instancia, borrador de la presentación, decisiones de las instancias. |
| `datos/` | Listas de obtención/spoilers (versión completa y la recibida), `.sav`, tabla de formatos. |
| `historico/` | Entregas originales de E1/E2, informes iniciales, zips del bundle y paquetes enviados a las instancias. |

## Requisitos y cómo probar
Node 18+, Python 3.10+, sin red. Con la ROM en `rom/`:
```
export TRE_ROM=$PWD/rom/PkmnTeamRocket.gba
export TRE_SIM=$PWD/kit/simulador-tre/
node kit/porybattle_rom/tests/test_b3_driver.js        # individual, ~1,5 min
node kit/porybattle_rom/tests/test_b3_doubles.js       # dobles, ~1,5 min
(cd entregas/E1_texto && node tests/test_text.js && node tests/test_dobles_text.js)
(cd entregas/E2_puente && python3 tests/test_fake.py && python3 tests/test_rom.py)
(cd entregas/E3_sav_formatos && bash run_all.sh)
(cd entregas/A_datos && python3 tests/test_a_datos.py)
(cd entregas/B_eventos && python3 tests/test_schema_v1_1.py && python3 tests/test_map_events.py)
(cd entregas/C_objetos && node tests/test_c_objetos.js)
(cd entregas/integracion && node tests/test_move_trace.js && node tests/test_block_exp.js)
(cd kit_python/porybattle && for t in test_engine test_analitica test_b1_rom test_b2_hooks; do python3 tests/$t.py; done)
```
Resultados de esta batería ejecutada sobre este mismo árbol: ver `01_ESTADO_Y_PENDIENTES.md`.
Nota: `entregas/integracion/tests/test_block_exp.js` tenía una ruta al módulo E1 de la estructura anterior; está ajustada a este árbol.

## Reglas heredadas del trabajo con las instancias
No editar `kit/porybattle_rom/driver.js` ni `kit/simulador-tre/` desde un módulo (usa los hooks `b.on("step"|"tick"|"applied")`); no inventar datos de juego; marcar NO VERIFICADO lo que no se probó.
