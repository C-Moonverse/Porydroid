# Reconciliación de stats (documento CAMBIOS_en_STATS__TIPOS_y_HABILIDADES)

Criterio: stats Hackrom del documento > TREGuia > dex.json (legacy). Solo se aplican valores cuyo Total cuadra con la suma.

## A. Aplicados (sobrescriben TREGuia)

| Forma | TREGuia | Documento |
|---|---|---|
| SANDSLASH | 75/100/120/25/75/65 | **75/100/120/25/75/70** |
| HITMONCHAN | 50/105/99/35/110/76 | **60/105/99/35/110/76** |
| JYNX | 65/50/45/115/105/95 | **75/50/45/115/105/95** |
| ARIADOS | 70/100/70/70/70/75 | **70/100/70/35/70/75** |
| MEGA HOUNDOOM | 85/80/90/145/95/115 | **85/90/90/145/95/115** |
| MEGA ABSOL | 65/154/75/125/75/151 | **65/150/90/135/90/115** |
| AZELF | 75/80/70/125/105/125 | **75/80/70/135/95/125** |
| BRAVIARY: | 100/123/85/58/85/80 | **100/123/85/58/85/90** |
| MEGA MAGEARNA | 115/125/115/185/115/95 | **95/95/115/170/115/110** |

## B. No aplicados: total del documento incorrecto (confirmar)

| Forma | Suma de stats | Total escrito |
|---|---|---|
| LAPRAS (oficial) | 540 | 535 |
| MEGA SHARPEDO (oficial) | 570 | 560 |
| LUNATONE (hackrom) | 520 | 510 |
| SOLROCK (hackrom) | 520 | 510 |
| TROPIUS (hackrom) | 520 | 540 |

## C. Sin correspondencia de forma en TREGuia (26)

MEGA CHARIZARD Y, MEGA CHARIZARD X, SANDSLASH ALOLA, WEEZING-GALAR, URSALUNA LUNA CARMESÍ, MEGA ABSOL Z, DEOXYS NORMAL, DEOXYS-A, DEOXYS-D, DEOXYS-V, HONCHCROW, GARCHOMP MEGA Z, GIRATINA ORIGEN, SHAYMIN CIELO, DARMANITAN ZEN, DARMANITAN GALAR, DARMANITAN GALAR ZEN, BRAVIARY HISUI:, KELDEO FORMA BRÍO:, XERNEAS MODO ACTIVO:, VIKABOLT, MAGEARNA ORIGINAL, MEGA MAGEARNA ORIGINAL, POLTEAGEIST FORMA GENUINA, SINISTCHA FORMA EXQUISITA, ZARUDE DADA:

Son formas Mega X/Y, regionales (Alola/Galar/Hisui), Deoxys, Darmanitan, Mega Magearna Original, etc. Hay que mapearlas a su form_key antes de aplicarlas.

## D. Sin dato en el documento

Las especies que no aparecen en el documento usan TREGuia. Las listas anteriores de 33 casos sin doc quedan resueltas: la mayoría no están en el documento.


## Estado final (cierre)
- **B resuelta**: los 5 totales distintos son stats potenciados a propósito; las capturas del juego coinciden con TREGuia (Lapras 550, Mega Sharpedo 640, Lunatone/Solrock/Tropius 520). Sin cambios de datos.
- **C resuelta**: las 26 formas sin correspondencia están mapeadas en `stats_reconciliacion.json` → `sin_correspondencia_forma_resuelta`. Mega Absol: idx 1 (Espejomágico) y idx 2 (Cortante, "2ª mega"); "Absol-Z" no es nombre de juego. Magearna y Darmanitan Galar/Zen: manda `formas_usuario_pokemon_data.json`.
- Rastro solo en Mega Alakazam: correcto.
