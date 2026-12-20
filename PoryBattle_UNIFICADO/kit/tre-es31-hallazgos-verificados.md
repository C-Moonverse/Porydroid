# TRE ES 3.1: hallazgos verificados (simulador, Fases 1 a 5)

ROM: `PkmnTeamRocket.gba`, POKEMON EMER / BPEE01, SHA-1 `32d9e438ab791a0477fffe9f1cca750cab5a4a80`, 32 MB, nivel máximo 150. Según la lista del usuario, la RAM es igual que en la 3.0.8.

## Tablas en ROM
| Tabla | Dirección | Stride | Entradas |
| :--- | :--- | :--- | :--- |
| gMovesInfo | 0x08939A4C | 0x3C (prioridad y flags en +0x14) | 935 |
| gSpeciesInfo | 0x089758C0 | 0xA8 | 1699 |
| gAbilitiesInfo | 0x08E65B68 | 0x1C | 320 |
| gItemsInfo | 0x088D17EC | 0x2C | 1049 |
| gExperienceTables | 0x08A2A84C | 151*4 | 6 |
| sSubstructOffsets | 0x08975588 | 24 | 4 |

## Substruct0 de TRE
`species:11|tera:5; heldItem:11|5; exp:24|nickname11:8; ppBonuses; friendship; ball:6|nickname12:8|2`.

## Confirmado en ejecución
- gBattleTypeFlags 0x020000A8, gBattleOutcome 0x02000122, gBattleMons 0x0200055C (0x68 por combatiente), gEnemyParty 0x02039370, gPlayerParty 0x020395C8.
- gMain 0x03005CCC (callback2 en +4, state en +0x438). CB2_InitBattle 0x08079658.
- Puntero a gAiThinkingStruct en 0x02000434; aiFlags u64[4] en +0x14. gDebugAIFlags 0x02000BA0, gIsDebugBattle 0x02000BA8.
- gPlayerPartyCount 0x02039369, gEnemyPartyCount 0x0203936A.
- gActionSelectionCursor 0x020003D4. Con el menú de acción abierto, el controlador del jugador vale 0x0805500D.

## Diferencias de TRE que afectan a las reglas
- B_VAR_NO_BAG_USE y B_FLAG_SLEEP_CLAUSE no están asignadas. La mochila se bloquea filtrando la entrada y las cláusulas se validan en el equipo.
- Fisura, Guillotina y Frío Polar tienen el efecto 1 (golpe normal), no OHKO.
- Los efectos de objeto no coinciden con la 1.14.4 (Roca del Rey 136, Colm.Agudo 141). Los objetos prohibidos se identifican por ID.
- IDs verificados por nombre en la ROM. Habilidades prohibidas: 141 Veleta, 71 Trampa Arena, 23 Sombratrampa, 8 Velo Arena, 81 Manto Níveo. Objetos: 485, 513, 478, 479, 424. Efectos: 14, 86, 261, 105, 333, 330, 336, 153; sueño = efecto 2 o 308 con argumento 1.

## Estado del simulador
- Battle Bridge en C (bridge.c) compilado con libretro-mgba a WebAssembly (955 KB). La misma app sirve para PC (lanzador en localhost o PWA de escritorio) y para móvil (PWA con controles táctiles).
- Verificado: C y Python dan los mismos bytes en 300 equipos aleatorios, hay combates completos en Node y en Chrome headless, y el diseño se ha probado en móvil en vertical y en horizontal.
- Sin probar: rendimiento en un móvil real. Tampoco hay builds nativos de Android ni de iOS.
