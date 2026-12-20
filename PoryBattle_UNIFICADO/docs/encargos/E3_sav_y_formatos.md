# ENCARGO E3 — Lector de .sav completo y validador de formatos
## Parte A — .sav
### Objetivo
Leer **todos** los Pokémon del .sav (equipo y cajas) y convertirlos al formato de specs del simulador, para poder elegirlos al armar un equipo.
### Entregable (`entregas/E3_sav_formatos/savtool/`)
1. `savtool.py` (o `.js`, a tu elección): reconstruye el flujo de sectores, decodifica equipo y cajas (checksum válido), calcula el nivel de los Pokémon de caja con la experiencia (`out/catalogos/experience.json`; el box mon no guarda nivel), y exporta JSON en formato de spec del simulador.
2. Resolver, con **evidencia**, estos dos campos que hoy no están localizados: (a) la naturaleza real cuando difiere de `personalidad % 25` (en el equipo, un Ho-Oh tiene Sassy aunque su personalidad da Naughty; para las cajas no hay stats guardados para deducirla); (b) el slot de habilidad. Si con este .sav no se puede, **no lo inventes**: el informe lo dice y propone qué dato adicional haría falta (otro .sav, un Pokémon conocido, una captura de pantalla del juego).
3. `tests/`: checksums, 6 del equipo contra los stats guardados (ya coinciden), y una prueba de que cada Pokémon exportado pasa `engine.validate(team, "normal")` del simulador por lotes de 6.
4. `INFORME.md` con la tabla de los Pokémon encontrados, los no válidos y por qué.
### Criterios
- Todos los candidatos con checksum válido se exportan o se explican (¿huevo? ¿vacío? ¿corrupto?).
- Ninguna naturaleza ni habilidad no verificada se presenta como cierta: se marca `"origen": "personalidad"|"stats"|"verificado"`.

## Parte B — Validador de formatos
### Contexto
Competitivo tendrá formatos: FFA, AU, Ubers, OU, UU. **Las listas de bans no existen todavía**; las dará la persona dueña del proyecto. Tu trabajo es el mecanismo, con las listas vacías o con datos de ejemplo claramente marcados como ejemplo.
El simulador valida cláusulas de Smogon [Gen 9] OU **dentro del WASM, atadas a la dificultad** (`engine.validate(team, "competitivo")`) y no prohíbe especies por tier. Para FFA no hay forma de tener la IA competitiva sin cláusulas (limitación del WASM): en ese caso el formato debe indicar `difficulty_engine: "dificil"`.
### Entregable (`entregas/E3_sav_formatos/formatos/`)
1. `formatos.json`: esquema por formato — `id`, `nombre`, `usa_clausulas_smogon` (bool), `especies_prohibidas[]`, `especies_permitidas` (`null` = todas), `habilidades_prohibidas[]`, `objetos_prohibidos[]`, `movimientos_prohibidos[]`, `dificultad_motor` (`"competitivo"` si usa cláusulas, `"dificil"` si no), `notas`. Los cinco formatos con listas vacías.
2. `formatos.js`: `validateFormat(engine, team, formatId)` → `{ok, dificultad_motor, errores:[{pokemon, campo, mensaje}]}`. Si el formato usa cláusulas, delega en `engine.validate`; añade las listas por especie, habilidad, objeto y movimiento. Usa ids internos (no número de Pokédex) y nombres de los catálogos.
3. `LISTAS.md`: cómo rellenar cada lista (por nombre o por id), con un ejemplo.
4. `tests/`: el equipo de `kit/equipo_final_sav.json` **falla OU por el movimiento 4 del Pokémon 5 (Hipnosis de Crobat-&, cláusula de sueño)** y pasa FFA; pruebas con listas sintéticas para cada tipo de bloqueo; un equipo con un Pokémon prohibido por especie.
5. `INFORME.md`.
### Criterios
- Ningún formato trae bans reales inventados.
- Los errores citan Pokémon y campo exactos y coinciden con los del WASM cuando delega.
- Documenta qué combinaciones formato-IA son imposibles hoy (FFA con IA competitiva, equipos que rompen cláusulas con IA competitiva).

## No toques
`driver.js`, `simulador-tre/`, `sav_reader.py` original (cópialo si lo reutilizas).
