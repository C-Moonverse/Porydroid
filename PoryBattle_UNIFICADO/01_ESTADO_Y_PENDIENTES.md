# Estado y pendientes (2026-12-17)

## 1. Pruebas ejecutadas sobre ESTE árbol (con la ROM real)
| Módulo | Resultado |
|---|---|
| Conductor ROM, individual (`kit/porybattle_rom`) | 12/12 |
| Conductor ROM, dobles | 17/17 |
| Motor Python de respaldo: `test_engine` / `test_analitica` / `test_b1_rom` / `test_b2_hooks` | 16/16 · 7/7 · 5/5 · 31/31 |
| E1 texto: individual / dobles | 49/49 · 15/15 |
| E2 puente: sin ROM / con ROM | 73/73 · 29/29 |
| E3 `.sav` y formatos (`run_all.sh`) | TODO OK (formatos 53/53, savtool, equipo, habilidad) |
| A datos y formatos | 39/39 |
| B eventos: esquema v1.1 / mapeo | 16/16 · 16/16 |
| C objetos y mochila | 29/29 |
| Integración: movimiento del rival / bloqueo de EXP | 4/4 · 4/4 |
Lo que pasan las pruebas no prueba que el comportamiento sea correcto: ver los defectos conocidos.

## 2. Qué entregó cada pieza
- **Conductor ROM**: individual y dobles (dos elecciones por turno, objetivos, cambios y reemplazos forzados), log con replay idéntico **entre procesos** (el reloj del sistema se congela mientras corre el emulador), identificación de activos por personalidad (robusto a Impostor), hooks `step/tick/applied`, `UnsupportedAction` para objetos.
- **Motor Python** (respaldo): reglas aproximadas; `UnsupportedFeature` rechaza lo que no simula; medido contra la ROM en B1 (daño dentro del rango salvo habilidades y ≤3 HP de redondeo).
- **E1**: texto de batalla en español con el frame de cada mensaje, introducción completa, dobles; hojas de capturas como evidencia visual.
- **E2**: protocolo JSON-lines Node↔Python, cliente con errores tipados, `apply_turn` para dobles, adaptador de plugin que publica eventos del esquema, sin procesos huérfanos.
- **E3**: `savtool` verificado contra la ROM (orden de subestructuras, sectores de 0xFF4, naturaleza con menta, slot de habilidad, nivel por experiencia, 17 cajas) y validador de formatos con listas vacías por defecto.
- **A**: listas de obtención/spoilers en JSON, modelo de 4 dificultades con subformatos de Competitivo, informe de movimientos OHKO, política de EVs > 510 (válidos por diseño) y de EXP.
- **B**: esquema de eventos **v1.1 aditivo** (v1 intacto) con cambio, curación, KO, movimiento del rival y batallador/objetivo en dobles; mapeo desde el conductor.
- **C**: objetos equipados por el set (verificado con Restos), mochila siempre bloqueada con pruebas de rechazo en las 5 dificultades; la parte de velocidad es solo contrato.
- **Integración**: movimiento del rival leído de RAM (`0x02000556`) y bloqueo de EXP por RAM.

## 3. Correcciones a cosas que dije antes (mías)
1. **«No se puede escribir RAM ni guardar/restaurar estado»: falso.** La RAM está en el `HEAPU8` del WASM. Verificado hoy: escritura visible desde el juego, y guardar (≈78 ms) / restaurar (≈31 ms) copiando los 124 MB de memoria; un turno restaurado sale idéntico y se pueden probar jugadas distintas desde el mismo punto. Esto abre la búsqueda con ramas usando el motor de la ROM (cada acción sigue costando ~1–2 s de emulación).
2. «Competitivo rechaza legendarios»: falso (rechazaba un movimiento de sueño).
3. «El replay es reproducible»: solo lo era dentro de un proceso; el juego leía el reloj del sistema. Corregido.
4. «La mochila de Fácil la hago yo solo»: la mochila de Fácil está vacía. Hoy la política es mochila bloqueada siempre.
5. El primer lector de `.sav` tenía 4 entradas de la tabla de subestructuras cambiadas (afectaba al 14 %), sectores de tamaño equivocado y la habilidad fija en 0; el checksum válido no lo detectaba. Sustituido por `savtool` de E3.
6. Verificar un cambio comparando especies falla con Impostor/Transformación; se compara la personalidad.

## 4. Defectos conocidos (sin corregir)
- **`block_exp` altera el daño de los Pokémon por debajo de nivel 100.** Fuerza el nivel en RAM y la fórmula de daño lo usa: medido hoy, Mew nivel 50 inflige 61 en lugar de 33 (×1,85). No usar con sets de nivel < 100. Alternativa a investigar: anular la ganancia de experiencia sin tocar el nivel.
- El informe de **C** concluye «no hay escritura de RAM»: desfasado por el hallazgo de integración. Sus conclusiones sobre cambiar objetos a mitad de combate y sobre acelerar deben revisarse.
- El WASM **rechaza más de 510 EVs** en las 5 dificultades (validación previa al arranque), aunque el diseño los considera válidos. Opciones sin verificar: arrancar con EVs legales y escribir los stats en RAM, o pedir al autor del simulador que quite el límite.
- Cláusulas de Competitivo atadas a la dificultad: prohíbe habilidades, objetos y movimientos concretos y **todos** los movimientos de sueño; no prohíbe especies por tier. FFA/AU sin cláusulas solo tienen la IA de Difícil, salvo que se reescriban los flags de IA en RAM tras el arranque (sin verificar).
- El store de Porydroid tiene Anillo Ígneo, Hidrocañón y Planta Feroz en potencia 105 / precisión 95; la ROM dice 100 / 100.
- La lista de obtención/spoilers que recibí en el último mensaje del chat (`datos/LISTA_OBTENCION_SPOILER_1_recibida.txt`) solo contiene la sección «no obtenibles pero NO spoiler»; la lista completa con spoilers es `datos/LISTA_OBTENCION_SPOILER.txt` y es la que usó A.
- Habilidades en el motor Python de respaldo: ninguna se simula (Intimidar medido en B1). En modo ROM las resuelve el juego.

## 5. Pendiente
**Decisiones del dueño**
1. Adoptar el esquema v1.1 en Porydroid (actualizar `contratos/INTERFACES.md` y `compat.json`; propuesta de versión del plugin: 0.3.0).
2. Dónde corre: servidor, Codespace o APK. El conductor usa Node y `fs`; un APK necesita una versión de navegador y deja sin uso el puente Python. La ROM no debe distribuirse: cada persona carga la suya.
3. Listas de bans por formato (las estructuras existen, las listas de bans están vacías).
4. Qué hacer con los movimientos OHKO si el informe de A encuentra alguno (el dueño cree que ya no existen).

**Trabajo técnico (por prioridad sugerida)**
1. Rehacer el bloqueo de EXP sin alterar el nivel de combate.
2. Reexaminar C con la escritura de RAM: objetos a mitad de combate, velocidad (opciones de escena de batalla y velocidad de texto), flags de IA desacoplados de la dificultad, EVs > 510.
3. Exponer `snapshot()/restore()` en el conductor y medir una búsqueda con ramas.
4. Elegir como rival a un entrenador del juego (equipo y flags reales de la ROM): requiere la tabla de entrenadores, que no está en los hallazgos.
5. Empaquetar como plugin de Porydroid (`plugin.json`, versión, registro) y actualizar `INTERFACES.md`.
6. Versión de navegador del conductor si se va a APK.
7. Gerente-Z y Maestro-&: se ignoraron a petición del dueño; al integrarlos habrá que reparar enlaces y rutas.
