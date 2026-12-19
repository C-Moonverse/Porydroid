# ORDEN — Instancia de Ranker-X: de calculadora a analista (2026-12-17)

**Para:** instancia que mantiene `porydroid/plugins/ranker/`.
**De:** coordinador (dueño). Plan completo en el doc «Plan de entrenamiento de Ranker-X» (claude.ai/artifact/1VvQUEBduJ8WQwyqgF2J4A).
**Estado:** orden de trabajo. Los puntos marcados ⚠️ los decide el dueño: no implementar ni inventar hasta que confirme.
**Alcance del motor de cálculo (E2, puente Python↔Node con la ROM):** lo gestiona el dueño. Esta instancia **no lo toca**; solo consume su interfaz cuando el dueño la entregue.

## 0. Punto de partida (verificado 2026-12-17)
Sobre `Ranker_ORDEN_competitivo_2026-12-17.zip` (ORDEN anterior ya cumplida, `run_tests.sh` pasa):
- Ranker usa reglas fijas: 8 criterios por Pokémon y 6 por equipo, cada uno con un umbral numérico. Veredicto = peor estado.
- Ya no usa datos de aventura (hard/entrenadores/jefes). `amenazas_metajuego` sale «sin datos».
- `capacidades.py` clasifica movimientos por función con listas de nombres.
- Ranker no calcula daño, no cruza miembros del equipo ni declara intención.

## 1. Principio rector
Ranker debe **explicar qué dibuja**. Cada análisis cumple cuatro obligaciones:
1. **Intención:** formula el plan que cree que sigue el set, con las pistas que lo sostienen.
2. **Evidencia:** toda afirmación cita un hecho recalculable (daño, velocidad, tabla de tipos, movepool) o declara que es opinión y de qué fuente.
3. **Coherencia:** comprueba que el set cumple su propio plan y señala contradicciones.
4. **Contexto:** juzga al Pokémon dentro del equipo y frente a rivales concretos. Sin fuente de metajuego, lo dice; no la inventa.

«Entrenar» **no** es ajustar pesos de una red. Se construye con: base de hechos calculados + rúbrica de razonamiento + casos de referencia aprobados por el dueño. El fine-tuning no está verificado como posible aquí y queda fuera.

## 2. Reglas de trabajo
- Mantener ids `R-*`, la estructura de `docs/ESQUEMA_EVALUACION.md` y el contrato de rutas (`ranker.evaluacion/1`). Lo nuevo va como campos adicionales (p. ej. `analisis`), sin romper los existentes.
- Cada afirmación lleva `ref` con fuente y fecha.
- Datos de movimientos y movepools: solo de `porydroid/data/`. No duplicar.
- No inventar datos de juego. Lo que falte se deja «sin datos» y se reporta.
- Marcar PENDIENTE / NO VERIFICADO lo no comprobado. Nunca «aprobado» sin comprobación.
- No tocar la evaluación de aventura de Analista-Y.
- Copiar, no mover, hasta la integración. Archivos a entregar ≤ 30 MiB; excluir `__pycache__`.
- Sin aserciones triviales ni `or True` en las pruebas. `run_tests.sh` debe pasar al cerrar cada fase.
- Texto visible en español.

## 3. Fases y puertas
Cada fase termina en una puerta. No pasar a la siguiente sin cumplirla.

### Fase 1 — Casos de referencia
- **Dueño:** escribe 30–40 casos (sets y equipos) con veredicto y razón como los daría una persona. Los tres de la ORDEN anterior abren la lista: Zapdos (pivot de lluvia), Tapu Lele (switcher de campo), Relicanth-P (atacante de cierre con desgaste).
- **Instancia:** prepara el formato y el cargador. Propuesta (confirmar con el dueño):
  - `tests/casos_referencia/*.json` con `{id, tipo: "set"|"equipo", entrada (formato Showdown o contrato), plan_esperado, veredicto_esperado, razones[], aprobado_por, fecha, particion: "ajuste"|"reserva"}`.
  - Un cargador que valida la forma y rechaza casos sin `aprobado_por` ni `fecha`.
  - La partición `reserva` no se usa para ajustar la rúbrica; solo para la medición final.
- **Puerta:** el dueño aprueba la lista. Hasta entonces, ninguna fase posterior da por buena su calidad.

### Fase 2 — Base de hechos (motor de cálculo)
- Entrega del dueño vía E2. Esta instancia solo define **qué necesita** y lo deja como interfaz:
  - stats finales (nivel, EVs, IVs, naturaleza);
  - daño de un movimiento de A contra B (rango mínimo-máximo) con objeto y habilidad;
  - golpes para derribar;
  - quién va primero (velocidad final, prioridad, Pañuelo).
- Mientras no haya motor, estos campos quedan «sin datos»; no se estiman con fórmulas propias sin que el dueño lo apruebe.
- ⚠️ PENDIENTE: confirmar que E2 expone cálculo de daño. Si no, el dueño decide entre ampliar E2 o una calculadora propia verificada contra la ROM.
- **Puerta:** los resultados coinciden con la ROM en un conjunto de combates comprobados por el dueño.

### Fase 3 — Perfil del set
Construir un perfil por Pokémon, **leído de los datos**, no de listas fijas:
- función y efecto real de cada movimiento (poder, precisión, prioridad `raw[6]`, descripción);
- efecto de la habilidad (descripción en los datos TRE) y del objeto;
- techo ofensivo, aguante y velocidad (cuando exista la fase 2);
- movepool y alternativas legales.

Lo que no se pueda derivar de los datos queda «sin datos» con la razón. Las listas de `capacidades.py` pasan a ser un respaldo declarado, no la fuente.
- **Puerta:** el perfil de los casos de referencia no tiene campos inventados.

### Fase 4 — Razonamiento
- Un modelo aplica la rúbrica (intención, evidencia, coherencia, contexto) al perfil del set y del equipo.
- Salida estructurada en `analisis`: plan inferido, evidencias (cada una con `ref`), contradicciones, desventajas, alternativas, veredicto.
- ⚠️ Decisión del dueño (§4-A): quién razona. Hasta que decida, implementar solo la **interfaz** (entrada = perfil, salida = `analisis`) con una implementación de reglas como respaldo.
- **Puerta:** en los casos de ajuste, el plan inferido coincide con el del dueño en el umbral acordado (propuesta: 80 %).

### Fase 5 — Verificación
- Las reglas actuales pasan de juez a **comprobadores**: rechazan toda cifra que no coincida con el motor y toda afirmación sin `ref`.
- **Puerta:** ninguna afirmación sin respaldo llega al usuario.

### Fase 6 — Contraste y ajuste
- Correr el conjunto completo y medir con la tabla del §5.
- Si el dueño decide una fuente de metajuego, entra aquí.
- **Puerta:** los umbrales acordados se cumplen en dos corridas seguidas.

## 4. Decisiones pendientes del dueño ⚠️
- **A. Quién razona.** Un modelo sobre los hechos del motor, o Ranker sigue siendo código y el modelo solo redacta. Hoy Ranker no llama a ningún modelo; la primera opción añade coste, latencia y dependencia externa.
- **B. Rivales de referencia** para techo, aguante y velocidad (lista curada, datos de Showdown, o solo capacidades calculadas). Es la misma decisión que la fuente de metajuego (§2.4 de la ORDEN anterior).
- **C. Quién escribe y aprueba los casos de referencia**; conviene que una parte la revise una segunda persona.
- **D. Heredadas, sin tocar:** herencia por Piedra Sagrada (Qwilfish ↔ Overqwil/Qwoltfish; Giro Mortífero) y severidad de debilidades 4x (`R-DEF-2`).
- **E. Confirmar** las reglas marcadas «regla Ranker, confirmar» en `capacidades.py` y `docs/ESQUEMA_EVALUACION.md` (precedencia de roles, umbral de dureza, funciones añadidas).

## 5. Cómo se mide (propuesta; el dueño fija los umbrales)
| Prueba | Qué comprueba | Umbral propuesto |
|---|---|---|
| Plan inferido | El plan atribuido coincide con el del dueño | 80 % de los casos |
| Evidencia | Cada afirmación tiene `ref` y la cifra coincide con el motor | 100 % |
| Set saboteado | A un set bueno se le cambia una pieza (objeto que choca con el plan, EVs que no sirven al rol); debe señalar la contradicción | 90 % |
| Mismo Pokémon, otro equipo | El veredicto cambia cuando debe (con y sin setter de lluvia) | todos los pares diseñados |
| Estabilidad | Misma entrada, mismo plan en varias corridas | 100 % en el plan (el texto puede variar) |
| Honestidad | Con datos que faltan responde «sin datos» | 0 datos inventados |

## 6. Riesgos
- El modelo puede afirmar algo falso con seguridad → mitigado por la fase 5.
- E2 puede no exponer cálculo de daño → ver fase 2.
- Los casos reflejan el criterio de una sola persona → segunda revisión.
- Un modelo puede variar el texto entre corridas → la estabilidad se mide sobre el plan.

## 7. Criterios de aceptación globales
- [ ] Lista de casos de referencia aprobada por el dueño y cargada con validación (fase 1).
- [ ] Interfaz del motor documentada; campos que dependen de él en «sin datos» hasta que exista (fase 2).
- [ ] Perfil del set leído de los datos, sin campos inventados (fase 3).
- [ ] `analisis` con plan, evidencias con `ref`, contradicciones y veredicto en los casos de referencia (fase 4).
- [ ] Verificación que bloquea cifras y afirmaciones sin respaldo (fase 5).
- [ ] Tabla del §5 medida sobre la partición `reserva`, con los umbrales fijados por el dueño (fase 6).
- [ ] `run_tests.sh` pasa y `HANDOFF_RANKER_REMODELADO.md` actualizado al cerrar cada fase.

## 8. Qué entregar
Por fase: zip solo con archivos cambiados (plugin, pruebas, docs, handoff), ≤ 30 MiB, sin `__pycache__`, más un informe corto: qué se hizo, qué quedó «sin datos», qué quedó PENDIENTE y qué necesita decidir el dueño.
