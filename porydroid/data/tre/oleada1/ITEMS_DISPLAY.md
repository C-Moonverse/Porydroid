# ITEMS_DISPLAY — Contrato de visualización de ítems (TRE → Porydroid)

## Objetivo
Los ítems **siempre** deben ser seleccionables y legibles en la UI aunque no exista sprite.

## Orden de preferencia (UI)

1. **Sprite local** entregado por el extractor (`sprite` path relativo, `sprite_status: ok`).
2. **Sprite del pack** de Porydroid si `pory_alias` coincide con un asset existente.
3. **Fallback sin imagen rota** (obligatorio):
   - Chip / badge con **iniciales** del nombre (2 letras) o icono genérico por `category`
   - Color de fondo por categoría:
     - `ball` → azul
     - `hold` → verde
     - `evolution` → morado
     - `tm` → naranja
     - `key` → dorado
     - `null` / desconocido → gris
   - **Siempre** mostrar el nombre del ítem como texto visible

## Regla de producto
Un ítem sin sprite **sigue siendo seleccionable y legible**. Nunca renderizar solo un `<img>` roto.

## Campos relevantes en `items_tre.json`
- `id`, `name` (ES), `code`, `category`, `pory_alias`, `sprite`, `sprite_status`
- `raw` conserva el array original de `calc.it` por si se necesitan flags/precios

## Estado actual de esta extracción
- Total ítems: ver STATS
- Sprites: ninguno empaquetado en Oleada 1 (`sprite_status: missing` en todos)
- Categorías: heurística por nombre (puede refinarse en Oleada 2/3)

## Oleada 3 (opcional)
Si se localizan iconos fiables en CSS/spritesheets de la guía → `items_sprites/`.
Si no → `items_missing_sprites.txt` y se mantiene este fallback.
