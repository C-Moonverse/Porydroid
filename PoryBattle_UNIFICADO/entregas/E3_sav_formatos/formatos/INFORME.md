# INFORME — Parte B: formatos de Competitivo

## Qué se entrega
- `formatos.json`: FFA, AU, Ubers, OU y UU, con **todas las listas vacías** (`especies_permitidas: null`). Ningún ban inventado.
- `formatos.js`: `validateFormat(engine, team, formatId, opts?)` → `{ ok, formato, dificultad_motor, usa_clausulas_smogon, errores: [{ pokemon, campo, mensaje, origen, especie }] }`.
- `LISTAS.md`: cómo rellenar las listas (por id, por nombre exacto o `{nombre, todos:true}`) y qué ya prohíbe el WASM.
- `buscar.js`: busca ids de especie/habilidad/objeto/movimiento en la ROM.
- `tests/test_formatos.js`: **53 pruebas** contra la ROM real.

## Resultado del caso pedido (equipo de `equipo_final_sav.json`)
| formato | resultado |
|---|---|
| OU (y AU, Ubers, UU con listas vacías) | **falla**: un solo error, `Pokémon 5: movimiento 4 prohibido por Smogon` (Crobat-&, Hipnosis), `campo: "moves[3]"`, mensaje literal del WASM |
| FFA | **pasa** con la IA `dificil` |

## Cómo funciona
1. Delega **siempre** en `engine.validate(team, dificultad_motor)`. El primer error del equipo completo se devuelve literal. Como el WASM devuelve **un solo error por llamada**, el validador también valida cada Pokémon por separado para listar todos los errores individuales, y aísla la cláusula de especie repetida pidiéndole al propio WASM que valide un equipo "limpio" que solo conserva las especies. No se reimplementa ninguna regla del WASM.
2. Sobre eso aplica las listas del formato. La habilidad se compara por la **habilidad efectiva** (slot vacío → la ROM usa el slot 0, medido).
3. Una configuración mala (nombre inexistente o ambiguo, id inexistente, dificultad inválida, formato desconocido) lanza `FormatoError`; nunca se ignora.

## Hallazgos sobre el WASM (medidos, no supuestos)
- Las cláusulas solo se aplican en `competitivo` e `imposible`, **no** en facil/normal/dificil.
- `engine.validate` con una **dificultad inventada devuelve `null`** (la acepta). Por eso `formatos.js` valida la dificultad por su cuenta.
- El puente puede lanzar una **excepción JS** (`Mote demasiado largo`) en vez de devolver texto; se captura y se cita como `campo: "nickname"`, `origen: "puente"`.
- El mensaje `objeto, habilidad o naturaleza no válidos` no dice cuál; el validador lo precisa mirando el spec (item inexistente, slot fuera de 0–2, naturaleza fuera de 0–24).
- `engine.find` **no sirve** para listas: ignora símbolos (`Crobat-&` devuelve el id 169, no el 1659). Se usa un índice propio por nombre exacto.
- **810 de 1.679 ids de especie comparten nombre con otra forma** (también `Crobat-&`: ids 1659 y 1660). Por nombre las listas serían ambiguas, así que el validador lo rechaza y pide el id.

## Combinaciones imposibles por límites del WASM (no del validador)
1. **FFA con la IA competitiva.** Las cláusulas van atadas a la dificultad; sin cláusulas solo hay IA `dificil`.
2. **Un equipo que rompa una cláusula (Hipnosis, especie repetida…) con la IA competitiva.**
3. **Cláusulas distintas por formato.** AU/Ubers/UU se diferencian de OU solo por sus listas.
4. **Activar o desactivar una cláusula suelta** (p. ej. permitir Hipnosis en OU): no es configurable.

## Qué no se probó / pendientes
- Las listas son sintéticas en las pruebas; hasta que el dueño las rellene no hay bans reales que verificar.
- `validateFormat` no valida que los movimientos sean **legales para la especie** (el WASM tampoco: medido, un Magikarp con Destructor, Golpe Kárate o Doblebofetón pasa `validate` en `dificil` y en `competitivo`; está cubierto por una prueba).
- El orden de los errores del mismo Pokémon es: primero los del WASM y luego los de la lista.
