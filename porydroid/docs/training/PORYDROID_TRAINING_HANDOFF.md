# Handoff: Entrenamiento / endurecimiento de la Trinidad + Maestro-&

**Destinatario:** instancia limpia de Grok.  
**No reimplementes Porydroid desde cero.** Trabaja sobre reglas, corpus TRE y criterios.  
**Objetivo:** Ranker-X, Analista-Y, Gerente-Z (y borrador Maestro-&) dejen de “decir cualquier cosa” y usen datos TRE reales + juicio inteligente.

---

## 1. Contexto del producto

Porydroid es companion local de **Pokémon Team Rocket Edition (TRE)**:
- Simulador hard (SE / OUT / CLEAN / THR)
- Ranker-X = coach **estructural de equipo** (no es el simulador)
- Analista-Y = narrativa post-simulación / juez retrospectivo
- Gerente-Z = QA / reconciliación de notas
- Rank Individual = dictamen de **un set** (puede ser alto si el set es sólido)

### Filosofía de juicio (actualizada 2026)

**No más criterios puramente clasificativos por tamaño.**

- Un **solo Pokémon** bien armado puede ser fuerte (Rank Individual puede dar B/A). No tiene por qué ser C o D solo por ser uno.
- Un **equipo de 6** puede ser **D** si todos sus integrantes son malos, no funcionan juntos, o no responden a amenazas reales del hard.
- Un monstruo de un solo slot (p. ej. estilo Eternamax) puede destrozar un sexteto completo: el tamaño no garantiza nada.
- Ranker-X y Analista-Y deben ser **jueces inteligentes retrospectivos**, no lectores de números ni scripts fijos de umbrales.
  - Ven el número, el Pokémon, el contexto del usuario y el corpus TRE.
  - Emiten juicio: “esto está bien porque…”, “esto puede ser malo…”, “cambia este move / item / orden…”.
- Modelo **híbrido mixto**: features engineered + corpus (sets/threats) + reglas de coach + narrativa profunda.  
  **No** LLM puro. **No** `if score > X → "A"` rígido sin mirar el mon y las amenazas.

Problema que se ataca:
- Veredictos genéricos
- Poca conexión con amenazas reales del hard TRE
- Falta de calibración vs sets rivales reales
- Castigo automático por tamaño que impedía reconocer sets individuales fuertes

---

## 2. Corpus obligatorio (ya extraído)

Paquete de datos: `treguia_porydroid_DEFINITIVO.zip` o carpeta `metagame_tre/data/tre/`.

| Archivo | Uso entrenamiento |
|---------|-------------------|
| `oleada1/trainers_hard_tre.json` | 212 combates, sets completos |
| `oleada4/corpus_sets_tre.jsonl` | **1859** sets línea a línea |
| `oleada4/corpus_threats_tre.json` | amenazas frecuentes |
| `oleada2/boss_usage_tre.json` | dónde aparece cada mon |
| `oleada2/movepools_tre.json` | legalidad de moves |
| `oleada1/items_tre.json` + abilities + moves | vocabulario TRE |
| `oleada1/species_tre.json` | stats/formas |

Cada línea de `corpus_sets_tre.jsonl` suele traer: species, level, types, ability, nature, item, moves, ivs, evs, region…

---

## 3. Qué significa “entrenar” aquí (sin GPU)

Sistema **híbrido mixto** (features + reglas de juicio + corpus):

### A. Ranker-X (prioridad 1)
1. Features ya en `core/features_tre.py` (~103 dims).
2. Ampliar con:
   - frecuencia del mon en `corpus_threats`
   - overlap de cobertura del equipo vs tipos de top threats
   - “set similarity” a sets del corpus (item+moves)
3. Calibrar pesos de ejes con etiquetas **débiles**:
   - Equipo 6/6 completo + buena cobertura + sets sólidos → score alto posible
   - 1 mon **bien armado** → puede ser alto en Rank Individual; en team rank se aclara contexto sin castigo a C automático
   - 6 mons basura / sin sinergia / sets vacíos → puede ser D
   - Sin items/moves → penalización fuerte (calidad de set)
4. Narrativa de juez: pilares de fortaleza/mejora + acciones concretas (“cambia este move”, “este mon sobra como clon”, “cierra amenaza X”).
5. Opcional: sklearn/XGBoost ligero sobre features prediciendo score sintético TRE.

### B. Analista-Y (prioridad 2)
- Juez retrospectivo post-simulación.
- Plantillas condicionadas a hechos + profundidad:
  - Si OUT alto y THR bajo → aval + consejo de pulido
  - Si OUT alto y THR alto → “ganas trueques pero hay matchups que te tumban”
  - Si CLEAN bajo con OUT decente → pide bulk/pivot, no otro breaker
  - Siempre citar **nombres de trainers/mons/amenazas** cuando existan
  - Integrar métricas reales; prohibido inventar %
- Tono de coach: “Esto es bueno porque…”, “Cambia X por Y…”, “Respeta esta amenaza…”.

### C. Gerente-Z (prioridad 3)
Checklist de QA automática (actualizada):
- Rank S/A con sets_e_items muy bajos → revisar
- Rank A en team con n=1 → aceptar solo si el veredicto aclara que es lectura de set (no de campaña)
- Analista menciona amenaza no listada en top_threats → flag
- Equipo 6/6 con score muy bajo → debe poder ser D (no forzar B por tamaño)
- PDF body length mínimo

### D. Maestro-& (borrador, prioridad 4)
Coach de partida / PoryBattle futuro:
- Input: timeline de turns o resumen de combate
- Output: 3 errores + 2 mejoras + mon MVP
- Base de conocimiento: corpus sets + typechart + amenazas

---

## 4. Protocolo de trabajo de la instancia entrenadora

1. Cargar `corpus_sets_tre.jsonl` y contar species/items más comunes.  
2. Generar `reports/corpus_stats.md` (top 30 threats, top items, distribución de niveles).  
3. Definir **50 equipos sintéticos** de evaluación:
   - 10 basura (sets vacíos / sin sinergia)
   - 20 mediocres
   - 20 “serios” inspirados en corpus
   - Incluir casos de 1 mon bien armado y de 6 mons basura
4. Correr `rank_team` / `rank_mon` y tabla de scores → `reports/ranker_calibration.md`.  
5. Ajustar pesos en `ranker.py` / `features_tre.py` hasta:
   - basura (sets vacíos / 6 clones sin cobertura) ≤ C/D
   - serios ≥ B (mayoría)
   - 1 mon bien construido puede ser B/A en Rank Individual
   - 1 mon en team rank no se degrada forzosamente a C
6. Redactar **prompt-specs** (system prompts) para Analista/Ranker/Maestro en `prompts/`.  
7. Entregar parches `.py` + reportes, no la app entera reescrita.

---

## 5. Prompt sugerido al abrir el chat entrenador

```text
Eres la instancia ENTRENADORA de Porydroid (TRE).
Lee PORYDROID_TRAINING_HANDOFF.md y usa data/tre/ (oleadas).

Filosofía: jueces retrospectivos inteligentes (híbrido mixto).
- Un mon bien armado puede ser fuerte.
- Un equipo de 6 puede ser D si no funciona.
- No scripts fijos solo por número; ven el Pokémon, las métricas y el corpus.

Tareas:
1) Estadísticas del corpus (sets, threats, items).
2) Suite de 50 equipos de calibración + tabla de notas Ranker-X.
3) Ajuste de pesos/reglas para que basura≠A y equipos serios suban; 1-mon no forzado a C.
4) Specs de prompts Analista-Y / Ranker-X / Maestro-&.
5) (Opcional) sklearn/XGBoost ligero sobre features_tre.

No clones la Guía TRE. No reescribas la GUI. Entrega parches y reports/.
```

---

## 6. Criterios de aceptación (actualizados)

- [x] 1 mon en Rank Team → no degradación forzada a C; se aclara contexto de “esqueleto”
- [x] 1 mon en Rank Individual bien armado → puede ser B o A
- [x] 6 mons con sets incompletos / sin sinergia → puede ser C o D (no S automático)
- [x] Veredictos mencionan amenazas del corpus o del sim cuando existen
- [x] Analista no contradice % del simulador
- [x] Analista y Ranker dan consejos concretos (“cambia move/item/orden”, “esto está bien porque…”)
- [x] Documento de calibración con ≥50 casos
- [x] Maestro-& solo spec + ejemplos, implementación mínima OK

---

## 7. Archivos de código relevantes

```
metagame_tre/core/ranker.py      # rank_team, rank_mon  (parches de juicio aplicados)
metagame_tre/core/features_tre.py
metagame_tre/core/analyst.py     # Analista-Y más profundo
metagame_tre/core/gerente.py
metagame_tre/core/tre_data.py    # corpus/threats loader
metagame_tre/core/maestro.py     # Maestro-& coach de partida
metagame_tre/core/pdf_report.py
metagame_tre/data/tre/oleada*/
```

---

*Handoff de entrenamiento — separar del chat de producto para no contaminar rate limits.*  
*Filosofía de juez retrospectivo híbrido — dic 2026.*
