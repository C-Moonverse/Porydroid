# E3 — Lectura del .sav y formatos de Competitivo: informe general

Entorno: Node 22, Python 3, ROM `PkmnTeamRocket.gba` con SHA-1 `32d9e438ab791a0477fffe9f1cca750cab5a4a80` (verificado). Prueba de arranque `test_b3_driver.js`: **11/11 OK**. No se tocaron `driver.js`, `simulador-tre/` ni el `sav_reader.py` original.

## Qué se entrega
| carpeta | contenido |
|---|---|
| `savtool/` | `savtool.py` (lector), `tests/` (5 conjuntos), `salida/` (JSON, specs y tablas de los dos `.sav`, y `equipo_final_sav_corregido.json`), `INFORME.md` |
| `formatos/` | `formatos.json` (5 formatos, listas vacías), `formatos.js` (`validateFormat`), `buscar.js`, `LISTAS.md`, `tests/`, `INFORME.md` |
| `run_all.sh` | ejecuta todo: `TRE_SIM=... TRE_ROM=... ./run_all.sh` |

## Resultados
- **Parte A.** Los dos `.sav` se leen completos: equipo 6+6, cajas 89 y 131 Pokémon, 3 extras, 4 no exportables explicados. **235 Pokémon exportados como spec; los 235 pasan `engine.validate(equipo, "normal")`** por lotes de 6. Los 12 del equipo, llevados a la ROM, reproducen exactamente los stats que guardó el juego.
- **Naturaleza: resuelta y verificada** — `(personalidad % 25) XOR (byte 0x12 >> 3)`. Incluye dos casos de menta (Ho-Oh, Milotic) donde la personalidad no la da.
- **Habilidad: resuelta y verificada hasta donde se puede medir** — slot en los bits 29–30 de la subestructura M; slot vacío cae al 0 (medido en la ROM). Falta solo una confirmación visual opcional (ver `savtool/INFORME.md`).
- **Parte B.** `validateFormat` delega en el WASM y añade listas. El equipo de `equipo_final_sav.json` **falla en OU** (`Pokémon 5: movimiento 4 prohibido por Smogon`, campo `moves[3]`, mensaje literal del WASM) y **pasa en FFA**. 53 pruebas.

## Hallazgos que el proyecto debería saber
1. **Error en `sav_reader.py`**: 4 entradas de `ORD` están cambiadas (3↔4, 9↔10). Afecta a ~1 de cada 6 Pokémon. La tabla correcta es la de la ROM.
2. **La skill `tre-sav` tiene mal el tamaño de sector**: son 0xFF4 bytes de datos, no 0xF80. Lista de correcciones en `savtool/INFORME.md`.
3. **`equipo_final_sav.json` tenía el slot de habilidad siempre 0** (marcador): 5 de los 6 Pokémon llevan otro. Versión corregida en `savtool/salida/`.
4. **El juego permite más de 510 EVs en total** (un Lugia con 639); el simulador lo rechaza.
5. **WASM**: las cláusulas solo actúan en `competitivo` e `imposible`; una dificultad inventada se acepta sin error; `engine.find` ignora símbolos; 810 de 1.679 ids de especie comparten nombre con otra forma.

## Decisiones y pendientes (para quien corresponda)
- **Rellenar las listas de bans de cada formato** (las define el dueño del proyecto; `formatos/LISTAS.md` explica cómo).
- **Aceptar los límites del WASM**: FFA solo con IA `dificil`; AU/Ubers/UU solo se distinguen de OU por sus listas; no se pueden cambiar las cláusulas por formato.
- **Opcional, para cerrar la habilidad:** captura de la pantalla de resumen de Mew, Solgaleo y Ho-Oh.
- **Sin identificar:** qué son los dos Pokémon "extra" (Aerodactyl-P, Spectrier) y los sectores id 15–27. Se exportan marcados como NO VERIFICADO.
- Cada `.sav` trae un huevo (Kurusu, japonés) que no se exporta.
