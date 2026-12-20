# Simulador de combate TRE ES 3.1

Simulador de combates sobre la ROM **Pokémon Team Rocket Edition Español 3.1**
(`PkmnTeamRocket.gba`, SHA-1 `32d9e438ab791a0477fffe9f1cca750cab5a4a80`). La ROM la aporta el usuario y no se incluye.

## Uso rápido

- **PC:** `python3 app/iniciar_pc.py`. Abre la app en `http://localhost:8765/`. Desde Chrome o Edge se puede instalar como aplicación de escritorio.
- **Móvil:** sirve la carpeta `app/` por HTTPS (por ejemplo, GitHub Pages) y ábrela en el navegador del móvil. Se instala como app (PWA). La ROM se carga desde el almacenamiento del teléfono y nunca sale del dispositivo.
- **Flujo de uso:** cargar la ROM (se comprueba el SHA-1), montar los dos equipos (editor visual o importación en formato Showdown), elegir formato y dificultad, y pulsar **Iniciar Combate**. Durante el combate hay botones para **Reiniciar Batalla** y **Editar Equipos**. Al terminar aparece el resumen.
- **Controles:** en PC, flechas, X = A, Z = B, A = L y S = R. En móvil, botonera táctil con cruceta, A, B, L y R.

## Arquitectura (sección 2 del plan)

| Capa | Archivos | Dónde corre |
| :--- | :--- | :--- |
| Núcleo de emulación | libretro-mgba compilado a WebAssembly (`build_wasm.sh`) | PC y móvil |
| Battle Bridge (C) | `bridge/bridge.c`, `bridge/host.c` | Dentro del mismo `.wasm`: el 100 % de la inyección se comparte |
| Interfaz | `app/index.html`, `app.js`, `bridge.js`, `style.css` | PC y móvil (diseño adaptable) |

El Battle Bridge en C es la versión de producción. `tools/` contiene la referencia en Python
(serializador, emulador headless, sondas). Los tests comprueban que C y Python generan los mismos bytes.

## Fases

1. **Offsets y catálogos:** `out/offsets_es31.json`, `tools/extract_catalogs.py`, `out/probe_tre_es31.lua`.
2. **Serializador de 100 B:** EXP de 24 bits y objeto de 11 bits (layout propio de TRE), checksum y cifrado.
3. **Combate directo:** desde la pantalla de título, usando el modo de combate debug compilado en la ROM
   (`gIsDebugBattle`, `gDebugAIFlags`). Formato 1 vs 1 o 2 vs 2, nunca en modo link. Se detecta `gBattleOutcome` y se genera un resumen.
4. **App de escritorio:** libretro-mgba embebido, teambuilder y pantalla de combate.
5. **Móvil:** compilación unificada a WebAssembly (PWA) con controles táctiles.

### Dificultades (3.2)

| Nivel | IA (`aiFlags`) | Mochila | Cláusulas |
| :--- | :--- | :--- | :--- |
| Fácil | CHECK_BAD_MOVE | permitida | — |
| Normal | BASIC (CHECK_BAD_MOVE, TRY_TO_FAINT, CHECK_VIABILITY) | bloqueada | — |
| Difícil | BASIC + HP_AWARE, TRY_TO_2HKO, SMART_SWITCHING, SMART_MON_CHOICES | bloqueada | — |
| Competitivo | SMART + HP_AWARE, WEIGH_ABILITY_PREDICTION | bloqueada | Smogon [Gen 9] OU |
| Imposible | SMART + HP_AWARE, TRY_TO_2HKO, PREDICT_SWITCH/INCOMING_MON/MOVE | bloqueada | Smogon [Gen 9] OU |

Cláusulas Smogon aplicadas a los dos equipos: Species, Nickname, OHKO, Evasion (movimientos, objetos y habilidades) y Sleep Moves.
Además se prohíben Moody, Arena Trap, Shadow Tag, King's Rock, Razor Fang, Baton Pass, Last Respects, Shed Tail y Tera Blast.
La detección se hace por código de efecto, habilidad u objeto de la ROM, no por nombre: en TRE, Fisura, Guillotina y Frío Polar ya no son OHKO.

## Tests

```bash
TRE_ROM=PkmnTeamRocket.gba python3 -m unittest discover -s tests   # Python + bridge C nativo + emulador
node tests/node_battle_test.js PkmnTeamRocket.gba                    # build WASM: combates completos
python3 tests/browser_test.py PkmnTeamRocket.gba capturas/           # app en Chrome (PC y móvil)
```

Dependencias de desarrollo: `pip install capstone pillow lupa playwright`, `apt install libretro-mgba emscripten cmake`.

## Límites conocidos

- **Rival:** aparece como el entrenador de debug de la ROM ("Debugger"). Sus datos son válidos y no dependen de ningún NPC del mapa (3.1).
- **Sin sonido:** el plan no lo pide.
- **Rendimiento:** en PC rinde unos 1.450 fps. No está medido en un móvil real.
- **Sin builds nativos:** no hay APK ni app de iOS. El plan admite la compilación unificada a WebAssembly como alternativa.
- **IA:** los bits de `aiFlags` siguen la expansion 1.14.4. Se ha comprobado que llegan al rival, pero no su efecto en el juego de TRE.
