# NAT_KEYS — Claves opacas de `nat.json` (Guía TRE)

Fuente: `dex/nat.json` (version 1).

## Resumen de claves

| Clave | Tipo | Tamaño | Interpretación |
|-------|------|--------|----------------|
| `v` | int | — | Versión del archivo |
| `tg` | dict | 127 | Tags / flags por species id → código corto (ej. `H` = hack/legendario marcado). Coincide en parte con `cards[].tg`. |
| `mg` | dict | 2 | Mega / formas relacionadas. Subclaves vistas: `it` (ítem → pares [base, mega form id]), `mv` (movimiento → pares). |
| `r` | dict | 1637 | Sets de referencia / ranker-style. species id → lista de `[tag, [level?], [move_ids…], 'label']`. Labels tipo “Gen 7 LC · …”. **No son sets oficiales Smogon del hack**; parecen plantillas importadas o de ranking. |
| `k` | dict | 350 | Grupos / clusters de ids (listas de species o form ids). Posible uso interno de filtros o “similares”. |

## Detalle

### `tg` (tags)
- Clave: species/form id (string).
- Valor: string corto (`H`, etc.).
- Uso sugerido en Porydroid: badge “cambiado / especial en TRE” si `H` u otros códigos relevantes.

### `mg` (mega / linked forms)
- `mg.it`: mapa ítem_id → lista de `[from_id, to_id]` (evolución/mega por objeto).
- `mg.mv`: mapa move_id → lista de `[from_id, to_id]` (mega por movimiento, si aplica).

### `r` (reference sets)
- Estructura por mon: lista de builds.
- Cada build: `[role_tag, [meta], [move_id, …], 'descripción']`.
- **Precaución:** no tratar como meta actual del hack sin validar; pueden ser restos de calculadora/ranker genérico.

### `k` (clusters)
- Clave string → lista de ids numéricos.
- Uso probable: agrupaciones internas (filtros UI, “familia de amenazas”, etc.). Conservar raw.

## Recomendación Porydroid
- Importar `tg` como flags en species.
- Usar `mg.it` / `mg.mv` para completar cadenas evo/mega si faltan en `evolution_tre.json`.
- `r` y `k`: guardar raw para Ranker/Analista (Oleada 4); no mostrar al usuario como “sets del hack” sin curación.
