# ENCARGO A — Datos, formatos y EXP bloqueada

Trabaja solo en `entregas/A_datos/`. Kit congelado salvo lectura de catálogos y `datos/`.

## Tareas (3)

### A1 — Listas de obtención / spoiler
- Parsear `datos/LISTA_OBTENCION_SPOILER.txt`.
- Producir JSON (o el formato que ya use E3) con categorías: `not_obtainable`, `coming_soon`, `spoiler`, `theoretical`.
- Criterio: lo que está en la lista no entra en formatos “limpios”; **todo lo demás se considera usable** en el simulador.
- Pruebas: carga, conteos por categoría, 5 nombres de control de cada categoría.

### A2 — Modelo de dificultades y subformatos Competitivo
- 4 dificultades: `facil`, `normal`, `dificil`, `competitivo`.
- Bajo `competitivo`: subformatos `au`, `ubers`, `ou`, `uu` (sin FFA; si aparece FFA en docs viejos, mapearlo a `au` o marcarlo deprecado).
- Documentar restricciones por subformato solo con lo ya medido o con datos de la lista; **no inventar bans de movimientos**.
- Verificar en catálogo de movimientos de la ROM si quedan OHKO; si hay alguno, listarlo (NO inventar que no existen).

### A3 — EXP bloqueada + nota EVs
- Localizar en ROM/simulador la **flag o condición de ganancia de experiencia** (comportamiento tipo nivel 100/150 o flag de batalla). Evidencia con prueba.
- Proponer (y si el kit lo permite sin tocar WASM compilado, implementar) **EXP bloqueada por defecto** en combates de simulador.
- Documentar en `INFORME.md`: EVs >510 son válidos en debug/rivales difíciles (Lugia del save de ejemplo: a propósito).

## Criterios
- Artefactos de datos versionables + pruebas ejecutables.
- INFORME con salidas reales y NO VERIFICADO donde toque.
- No editar `driver.js` ni recompilar WASM salvo petición explícita al coordinador.

## No toques
`kit/porybattle_rom/driver.js`, `entregas_base/` (solo lectura como referencia).
