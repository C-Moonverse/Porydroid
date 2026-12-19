# Ranker-X analista — entrega actual (2026-12-17)

## Estado
Sistema **mixto** (hechos TRE + motor Gen5+ + razonador + verificadores).  
**No** hay red neuronal por ahora: se retoma cuando PoryBattle esté listo y haya máquina para casos.

## Qué incluye este zip
Solo el **código del plugin Ranker** y tests/docs del remodelado.  
Hay que superponerlo sobre el **KIT Ranker completo** (con `porydroid/core` y `porydroid/data/`, incluido `abilities_es.json` y `tre/objetos/objetos_tre.json`).

## Pipeline
```
POST /api/ranker/analista  { "set": {...} }  o  { "text": "Showdown..." }
  → perfil (moves, stats, efectos habilidad/objeto)
  → motor Gen5+ (stats / daño fórmula / speed)
  → razonador v1.1 (roles: omni-buff, suicida, martillo, wallbreaker, Absol Z, …)
  → verificadores → texto_usuario
```

Rutas clásicas intactas: `/api/ranker/pokemon`, `/equipo`, `/pdf/...`.

## Archivos clave
| Ruta | Rol |
|---|---|
| `plugins/ranker/pipeline.py` | Entrada única `analizar_set` |
| `plugins/ranker/perfil.py` | Datos TRE + abilities_es + objetos_tre |
| `plugins/ranker/motor/` | Contrato + `motor_e2.py` (Gen5+/expansion) |
| `plugins/ranker/razonador.py` | v1.1 taxonomía setup / roles |
| `plugins/ranker/verificadores.py` | No publicar sin respaldo |
| `plugins/ranker/plugin.py` | Ruta `/api/ranker/analista` |
| `tests/casos_referencia/` | 3 ajuste + 3 reserva |
| `tests/test_*.py` | Fases 1–6, motor, ruta |

## Cómo probar (en el kit con data)
```bash
cd KIT_Ranker_analista_2026-12-17
python3 tests/test_ruta_analista.py
python3 tests/test_fase6_medicion.py
```

## Pendiente (no bloquea)
- Ampliar casos cuando haya tiempo (feedback puntual → razonador)
- Enganche daño nativo ROM cuando E2 lo exponga
- Red neural: aparcado
