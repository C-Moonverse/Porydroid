# STATS_OLEADA1

## Conteos

| Recurso | Cantidad |
|---------|----------|
| species (cards) | 1068 |
| forms totales | 1681 |
| dex_entries (con tx/ca) | 1412 |
| items | 363 |
| moves (calc) | 847 |
| abilities | 319 |
| natures | 25 |
| trainers (claves) | 212 |
| trainer difficulty variants | 424 |
| mons en equipos | 1859 |
| obtain rows | 1068 |
| evolution families | 393 |
| evolution edges | 671 |
| typechart size | 21×21 |

## Samples (5)

### species[0] (resumen)
```json
{
  "id": 1,
  "name": "Bulbasaur",
  "egg_groups": [
    "Monstruo",
    "Planta"
  ],
  "obtain_code": "g",
  "forms_count": 1,
  "first_form": {
    "form_id": 1,
    "form_key": "base",
    "name": "Bulbasaur",
    "types": [
      "Planta",
      "Veneno"
    ],
    "base_stats": {
      "hp": 46,
      "atk": 49,
      "def": 49,
      "spa": 65,
      "spd": 65,
      "spe": 45
    },
    "abilities": [
      "Espesura",
      "Sebo",
      "Clorofila"
    ],
    "category": "Semilla",
    "dex_text": "A BULBASAUR es fácil verle echándose una siesta al sol. La semilla que tiene en el lomo va creciendo cada vez más a medida que absorbe los rayos del sol.",
    "height_dm": 7,
    "weight_hg": 69,
    "sprite_index": 0,
    "icon_index": 0,
    "is_custom": false
  }
}
```

### dex_entries[0]
```json
{
  "species_id": 1,
  "form_id": 1,
  "form_key": "base",
  "name": "Bulbasaur",
  "category": "Semilla",
  "flavor_text": "A BULBASAUR es fácil verle echándose una siesta al sol. La semilla que tiene en el lomo va creciendo cada vez más a medida que absorbe los rayos del sol."
}
```

### items[0]
```json
{
  "id": "163",
  "name": "P.Espíritu",
  "name_en": null,
  "code": "H146",
  "category": null,
  "flags": [],
  "raw": [
    "P.Espíritu",
    "H146",
    0,
    0,
    80
  ],
  "sprite": null,
  "sprite_status": "missing",
  "pory_alias": null
}
```

### trainers[0] (resumen)
```json
{
  "key": "kanto|ISLA INTA|1",
  "region": "kanto",
  "place": "ISLA INTA",
  "trainer_id": "1"
}
```
difficulties: ['f', 'n']
team sizes: {f:3, n:3}

### moves[0]
```json
{
  "id": 1,
  "name": "Destructor",
  "name_en": "Pound",
  "type": "Normal",
  "type_raw": 1,
  "category": "physical",
  "power": 40,
  "accuracy": 100,
  "pp": 35,
  "description": "Golpea con las patas delanteras o la cola.",
  "category_code": "F"
}
```

## Problemas / advertencias

1. **Type chart 21×21**: no hay etiquetas oficiales de los 3 tipos extra del hack. Se exporta `tc_raw` + matriz numérica. Prefijo de 18 tipos = estándar ES (asumido).
2. **Sprites de ítems**: ninguno en Oleada 1. Fallback documentado en `ITEMS_DISPLAY.md`.
3. **Naturalezas plus/minus**: mapeo best-effort por orden/nombre estándar; verificar si el hack reordena.
4. **Dificultades trainers**: claves `f` y `n` conservadas; slots enteros del dump omitidos (46).
5. **changed_in_hack**: señal débil (`tg` no vacío). `calc.chg` tiene 146 entradas para análisis posterior.
6. **Movepools / boss_usage / encounters**: diferidos a Oleada 2 (datos crudos presentes en dump).
7. **Assets (sprites huecos)**: diferidos a Oleada 3.

## Módulos A–G

| Módulo | Estado Oleada 1 |
|--------|-----------------|
| A datos estructurados | ✅ species, moves, abilities, items, typechart, natures, trainers |
| B UI/lógica | ⚠️ parcial (obtain, evolution); movepools/boss_usage → Oleada 2 |
| C assets | ⏳ Oleada 3 |
| D metadatos | ✅ meta_tre.json |
| E oleadas | ✅ esta es Oleada 1 |
| F corpus IA | ⏳ Oleada 4 |
| G límites | ✅ documentado |

## Fuente dump
Archivos en `treguia_dump/` del package de handoff. Tamaños coherentes con la guía pública.
