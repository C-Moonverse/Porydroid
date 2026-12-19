# Mapas de zonas — Guía TRE

## Dos sistemas distintos

### 1) Hojas de casillas (objetos / MTs) — `bundles/mXX.webp`
- Fuente de datos: `mapas/mapas.json`
- 35 hojas. Cada hoja es una **spritesheet** de miniaturas de mapa.
- Tamaño lógico de celda en UI: **288×192** (cw/ch del JSON).
- Layout de hoja: **2 columnas** × `rows` filas (CSS `background-size: 200%`).
- 505 entradas (`o:*` objetos, `mt:*` MTs) apuntan a `bundle_index` + `row` + `col`.

### 2) Mapas de misiones secundarias — `sec/*.webp`
- 5 mapas grandes embebidos en el HTML de misiones (Anciana / Estafadores).
- No usan el sistema de casillas.

### 3) Boards regionales
- Mapas tipo tablero de región (si el path sigue vivo se incluyen en `boards/`).

## Archivos
- `mapas.json` — crudo de la guía
- `entries_clean.json` — entradas normalizadas con sheet/row/col
- `CATALOG.json` — inventario de imágenes + esquema
- `bundles/` — 35 webp
- `sec/` — 5 webp de misiones
- `boards/` — mapas regionales si se encontraron
