# Porydroid v1.1 + TREGuía DEFINITIVO + Trinidad (dic 2026)

## Qué se integró de verdad

### Assets (antes casi vacíos)
- `web/assets/minis_64/` — **1536** minis (rejilla Dex / listas)
- `web/assets/renders_front/` — **1597** renders LCD (ficha Dex)
- `web/assets/items_icons/` — **469** iconos de objetos
- `web/assets/mapas/` — boards / sec / bundles

### Datos
- `data/tre/oleada1–4` sincronizados con TREGuía DEFINITIVO
- `data/sprite_index_tre.json` — mapa nombre → icon_index / sprite_index

### UI
- Listas / rejillas: **minis** (`monSprite`)
- Ficha Dex abierta: **render** (`monRenderImg`)
- Fallback a `/static/sprites/pokemon/` si falta asset

### Ranker-X (arreglado)
- Bug crítico: `/api/rank_team` y `/api/rank_mon` leían el body **dos veces** → el request se colgaba para siempre.
- Ahora usan el `data` ya parseado en `do_POST`.
- Trinidad (ranker/analyst/gerente/maestro) integrada.

## Arranque
```bash
cd metagame_tre
python3 webapp.py
# http://127.0.0.1:8765/
```

## API útil
- `GET /api/health`
- `GET /api/sprite_index?name=Charizard`
- `POST /api/rank_team` `{ "members": [...] }`
- `POST /api/rank_mon` `{ "name": "Charizard", "item": "...", "moves": [...] }`
