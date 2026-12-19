# Porydroid 0.9.8 / 1.1 — Spec rígido: Analista-Y + Ranker-X + Gerente-Z + PDF

Nomenclatura (megas X/Y + eje Z de control):
- **Ranker-X** — crítica estructural / competitivo
- **Analista-Y** — veredicto post-simulación (tono orientativo, no punitivo)
- **Gerente-Z** — orquestación + QA de X/Y + pipelines de la app


Objetivo: dos asistentes **deterministas** (reglas + pesos + plantillas), no LLM obligatorio.
Ambos alimentan la UI y las presentaciones PDF. Cero prosa libre sin ancla a datos.

---

## 0. Principios anti-fallo

1. **Nunca inventar números.** Solo citar campos presentes en el payload.
2. **Máximo 1 veredicto principal + 3 bullets de soporte** (Analista). Ranker: nota + ≤3 críticas + ≤3 acciones.
3. **Prioridad fija de mensajes** (si hay conflicto, gana el de mayor prioridad).
4. **Idioma: español TRE.** Etiquetas: Objeto / Habilidad / Naturaleza (nunca item/ability crudos).
5. **Si falta dato:** omitir la frase; no rellenar con genéricos vacíos.
6. **Una acción concreta al cierre** del Analista (“respeta X”, “cambia item a Y”, “no leads vs Z”).
7. **PDF = render del mismo JSON de veredicto**, no un segundo narrador distinto.

---

## 1. Payload común (contrato de entrada)

### 1.1 Análisis individual (`AnalystInputMon`)

```json
{
  "mode": "mon",
  "pokemon": "Scizor",
  "level": 65,
  "level_mode": "fixed|scaled_per_team",
  "level_display": "65|Escalado (por rival)",
  "season": 1,
  "nature": "Firme",
  "ability": "Technician",
  "ability_es": "Experto",
  "item": "Revestimiento Metálico",
  "coverage": ["Bug","Steel","Ground","Ice"],
  "evs": {"h":0,"a":252,"d":4,"sa":0,"sd":0,"s":252},
  "role": {"id":"wallbreaker_phys","name":"Rompe-muros Físico"},
  "metrics": {
    "SE": 66.7, "OUT": 95.6, "CLEAN": 58.9, "THR": 13.7,
    "outspeed": 88.5, "outdamage": 99.6, "outbulk": 93.0,
    "teams_cleared": 47, "teams_total": 61, "teams_cleared_pct": 77.0,
    "total_enemies": 270
  },
  "effects": [
    {"kind":"item|ability|nature","name":"...","text":"..."}
  ],
  "top_threats": [
    {"enemy":"Greninja","level":58,"best_eff":2.0,"dmg":568}
  ],
  "suggested_item": "Revestimiento Metálico",
  "suggested_items": [{"name":"...","reason":"..."}],
  "user_stats": {"h":0,"a":0,"d":0,"sa":0,"sd":0,"s":0}
}
```

### 1.2 Equipo (`AnalystInputTeam` / `RankerInput`)

```json
{
  "mode": "team",
  "season": 1,
  "intent": null,
  "metrics": {
    "SE": 0, "OUT": 0, "CLEAN": 0, "THR": 0,
    "score": 0, "grade": "B",
    "v6_winrate": null
  },
  "members": [
    {
      "name":"Scizor","level":65,"item":"...","ability":"...","nature":"...",
      "coverage":["Bug","Steel"],"role":"Rompe-muros Físico",
      "moves": [],
      "evs": {},
      "SE":0,"OUT":0,"CLEAN":0,"THR":0
    }
  ],
  "residual_threats": [{"enemy":"...","level":50,"threatened_members":3}],
  "coverage_gaps": [],
  "bad_shared_weaknesses": ["Fire","Ground"],
  "speed_tiers": [{"name":"...","spe":100,"level":65,"role":"..."}],
  "roles_count": {"Rompe-muros Físico": 2}
}
```

`intent` opcional para coach:  
`null | "trick_room" | "hyper_offense" | "balance" | "stall" | "weather_sun" | "weather_rain" | "weather_sand" | "pivot" | "bulky_offense"`

---

## 2. Analista-Y post-simulación

### 2.1 Función

`build_analyst_verdict (Y)(input) -> AnalystVerdict`

```json
{
  "headline": "string ≤90 chars",
  "grade_tag": "S|A|B|C|D|—",
  "body": "string 2–4 frases, ≤420 chars",
  "drivers": ["≤3 strings, cada una anclada a métrica o amenaza"],
  "risks": ["≤2 strings"],
  "action": "1 string imperativa",
  "tone": "strong|solid|risky|weak",
  "tags": ["out_gt_clean","low_thr","item_synced", ...]
}
```

### 2.2 Scoring de tono (mon)

```
composite = 0.25*SE + 0.30*OUT + 0.25*CLEAN + 0.20*(100-THR)
```
- ≥78 strong
- ≥58 solid
- ≥42 risky
- <42 weak

Ajustes (suaves):
- OUT−CLEAN ≥ 25 → tag `out_gt_clean` (orientación a no encadenar)
- THR ≥ 45 → evita strong si el resto no compensa
- teams_cleared_pct ≥ 75 y THR < 20 → bonus de fiabilidad en run
- Lenguaje orientativo; el “castigo” estructural queda en Ranker-X

### 2.3 Prioridad de mensajes (mon) — orden estricto

1. **Tensión métrica** (si aplica): OUT vs CLEAN, SE vs OUT, THR alto vs resto bueno  
2. **Ancla de amenaza** (top 1–2 de `top_threats`)  
3. **Objeto/habilidad** solo si `effects` tiene texto útil o item == suggested_item  
4. **Rol en el run TRE** (lead / rompe / limpia / no sacrificar)  
5. **Acción** (siempre, última)

### 2.4 Plantillas de tensión (ejemplos rígidos)

- `out_gt_clean`: "OUT {OUT}% muy por encima de CLEAN {CLEAN}%: ganas el careo pero sales tocado; no encadenes si el siguiente rival es amenaza listada."
- `low_se_high_out`: "SE {SE}% moderado pero OUT {OUT}% alto: ganas por stats/velocidad más que por tipo; la cobertura extra importa menos que el timing de entrada."
- `high_thr`: "THR {THR}%: una parte relevante del hard te deja mal. Prioriza respuestas a: {t1}, {t2}."
- `clean_machine`: "CLEAN {CLEAN}% sólido con THR {THR}% bajo: perfil de limpieza fiable en la temporada."

### 2.5 Equipo — Analista

Mismos campos de salida. Prioridad:

1. Grade + score en headline  
2. Fortaleza dominante (SE/OUT/CLEAN)  
3. Riesgo dominante (THR / shared weaks / residual threats)  
4. Hueco de rol (3 breakers sin pivot, etc.)  
5. Acción de equipo (sustituir / reordenar / item)

### 2.6 Pseudo-código anti-fallo

```
assert metrics fields numeric or skip phrase
threats = top_threats[:2]
if not threats: skip threat sentence
if not effects: skip item/ability sentence
body = join non-empty parts with spaces
if len(body) > 420: trim from lowest priority part
action always present (fallback: "Revisa amenazas THR y el objeto sugerido antes de subir de temporada.")
```

---

## 3. Ranker-X competitivo (TRE Online + builder serio)

### 3.1 Función

`rank_team (X)(input, intent=None) -> RankerReport`

```json
{
  "score": 0-100,
  "grade": "S|A|B|C|D",
  "verdict": "≤160 chars",
  "plan_detected": "unknown|hyper_offense|balance|trick_room|...",
  "critiques": [
    {"severity":"high|mid|low","code":"SHARED_WEAK","text":"...","fix":"..."}
  ],
  "actions": ["≤3 strings"],
  "subs": [{"out":"Name","in_candidates":["A","B"],"why":"..."}],
  "checklist": {"coverage_ok":true,"roles_ok":false,...},
  "intent_fit": null
}
```

### 3.2 Checklist con pesos (suma base 100)

| Código | Qué mira | Peso | Penalización típica |
|--------|----------|------|---------------------|
| OFF_COVERAGE | SE equipo / gaps | 18 | −2 por hueco grave |
| DEF_SHARED | ≥3 mons weak al mismo tipo | 16 | −8 si 3+, −14 si 4+ |
| ROLE_BALANCE | ofensa + bulk + (pivot\|support) | 14 | −10 mono-rol |
| SPEED_CONTROL | alguien rápido o TR intent | 10 | −8 sin Spe alta ni TR |
| WINCON | plan detectado coherente | 12 | −10 sin plan |
| THREAT_RESIDUAL | residual_threats | 12 | −1.5 × min(6, n) |
| ITEM_SYNC | items no vacíos / exclusivos usados | 8 | −1 por slot vacío |
| DUP_ROLE | >2 mismo rol agresivo | 5 | −5 |
| SIM_SCORE | metrics.score del hard TRE | 5 | interpola |

Intent overlays:
- `trick_room`: exige ≥2 mons Spe baja o rol TR; premia bulky attackers
- `hyper_offense`: exige Spe alta + breakers; penaliza 3+ walls
- `balance`: exige mix offense/bulk

### 3.3 Críticas permitidas (catálogo cerrado)

Solo estos `code` (texto generado desde datos):

- `SHARED_WEAK` — "3+ débiles a {tipo}: un solo movimiento de ese tipo castiga el team."
- `NO_SPEED` — "Sin control de velocidad (nadie supera umbral / sin plan TR)."
- `ROLE_STACK` — "Demasiados {rol}; falta {rol_faltante}."
- `DEAD_SLOT` — "{name} aporta poco al plan {plan} (métricas bajas o rol solapado)."
- `HOLE_COVERAGE` — "Hueco ofensivo hacia {tipos}."
- `RESIDUAL_THREAT` — "{enemy} amenaza a {n} miembros; no hay clean claro."
- `ITEM_MISMATCH` — "{name}: item vacío o poco alineado al rol."
- `INTENT_MISMATCH` — "Pediste {intent} pero el team no lo sostiene."

Máximo 3 críticas, ordenadas por severity.

### 3.4 Coach de intención (interactivo mínimo)

Entrada extra del usuario: string libre → mapeo a `intent` por keywords:

```
trick room|tr|sala trampa → trick_room
ho|hyper|all out|barrido → hyper_offense
balance|balanced|semi → balance
stall|wall → stall
sol|sun|sequía → weather_sun
lluvia|rain → weather_rain
arena|sand → weather_sand
pivot|u-turn|volt → pivot
```

Respuesta coach (sin LLM):
- `intent_fit`: 0–100
- 3 mons candidatos del dex local filtrados por rol/base stats (heurística ya existente en spreads/roles)
- 1 línea de set hint por mon (item + naturaleza tipica del rol)

### 3.5 Límites honestos (declarar en UI)

- No es ladder de TRE Online en vivo (no hay API de meta scrapeada aún).
- Sin moveset completo, el ranker **no** juzga moves; solo especie/rol/item/EVs/métricas.
- Cuando haya moveset: penalizar falta de STAB y falta de tool de equipo (status/pivot) en fase posterior.

---

## 4. PDF — mismo cerebro, otra piel

### 4.1 Individual (1 página A4)

Orden de bloques (fijo):
1. Header Porydroid + temporada + nivel_display  
2. Identidad: nombre, tipos, ability_es, nature, item, chip de rol  
3. KPI ×4 (SE OUT CLEAN THR) con color por umbral  
4. OUT desglose + equipos limpiados  
5. **Veredicto = `AnalystVerdict.body` + drivers + action**  
6. Efectos | Amenazas (2 columnas)  
7. Cobertura + EVs footer  

### 4.2 Equipo (1–2 páginas)

1. Header + grade/score  
2. KPI equipo  
3. Veredicto analista + ranker.verdict  
4. Críticas del ranker (máx 3)  
5. Por miembro (sprite opcional, rol, 4 métricas)  
6. Residual threats + shared weaks  
7. Actions + subs  

### 4.3 Regla de oro

```
pdf_verdict_text == analyst.body
pdf_action == analyst.action
pdf_critiques == ranker.critiques  # solo team
```

Si se cambia el Analista, el PDF cambia solo.

---

## 5. Módulos a crear (implementación)

```
core/analyst.py      # build_analyst_verdict (Y)
core/ranker.py       # rank_team (X), map_intent, coach_hints
core/pdf_report.py   # mon_pdf, team_pdf (reportlab)
api endpoints:
  POST /api/analyze        → ya existe; enriquecer con analyst
  POST /api/analyze_team   → enriquecer con analyst + ranker
  POST /api/rank_team (X)      → ranker puro (sin sim larga)
  POST /api/coach          → intent + hints
  GET  /api/report/mon.pdf
  GET  /api/report/team.pdf
```

UI:
- Bloque "Veredicto" reemplazado por AnalystVerdict
- Team: pestaña o card "Crítica ranker"
- Botón Exportar PDF

---

## 6. Tests mínimos (antes de tocar UI)

1. Scizor T1 65 Metálico → tone solid/strong, menciona amenaza real si THR list no vacía  
2. Equipo 6 rompe-muros → ROLE_STACK high  
3. Equipo con 4 weak Fire → SHARED_WEAK high  
4. intent trick_room + team HO → INTENT_MISMATCH  
5. PDF individual genera archivo >0 bytes y contiene "Veredicto"  

---

## 7. Criterios competitivos fuente (resumen operativo)

Incorporados al Ranker (Smogon/team-builder practice, adaptados a TRE):
- Cobertura ofensiva y defensiva  
- Regla práctica: evitar ≥3 mons weak al mismo tipo  
- Roles: breaker / sweeper / pivot / tank / support (compresión de roles)  
- Speed control o wincon TR  
- Amenazas residuales sin respuesta  
- Plan de equipo explícito (wincon)  
- Items alineados al rol  

TRE-run específico (Analista):
- Limpieza de equipos hard (teams_cleared_pct)  
- Persistencia HP / sash en emulación  
- Nivel fijo vs escalado  
- Disponibilidad de objeto por temporada (si el dato existe)

---

## 8. Orden de implementación recomendado (pocas peticiones)

1. `core/analyst.py` + tests Scizor  
2. Enganche en `api.analyze_mon` / `analyze_team`  
3. `core/ranker.py` + `/api/rank_team (X)`  
4. UI textos veredicto  
5. `pdf_report.py` + botones export  
6. Coach intent mínimo

---

## 9. Gerente-Z (Padre / control de calidad + orquestación)

### 9.1 Responsabilidades

1. **QA de contratos** de Analista-Y y Ranker-X antes de UI/PDF  
   - Campos obligatorios presentes  
   - Límites de longitud  
   - Severities válidas  
   - Tono: reescribe restos punitivos evidentes  
2. **Notas cruzadas** si Y y X se contradicen en grado (optimista vs estructural duro)  
3. **Pipelines**  
   - `run_mon_pipeline(sim_result)` → Y + QA  
   - `run_team_pipeline(sim_result, intent?)` → Y + X + QA  
   - `manage_intent_coach(text)` → intent + hints  
4. **No recalcula daño ni combate.** Solo ordena y valida. Los números siguen saliendo del simulador / calc.

### 9.2 Salida unificada

```json
{
  "manager": "Gerente-Z",
  "analyst": { "...AnalystVerdict", "qa_notes": [], "qa_ok": true },
  "ranker": { "...RankerReport", "qa_notes": [] },
  "qa": {
    "analyst_notes": [],
    "ranker_notes": [],
    "cross_notes": []
  }
}
```

### 9.3 Módulo

`core/gerente.py` — única puerta recomendada desde `api.py` hacia veredictos.

### 9.4 Tono del Analista-Y (suavizado)

- Umbrales de tono más bajos (solid desde ~58, strong ~78).  
- THR se describe como “a respetar”, no como fracaso.  
- Acciones en forma de consejo (“Ten preparada una respuesta a…”), no castigo.  
- Ranker-X puede seguir siendo más duro en estructura; Z avisa si hay choque de tono.

