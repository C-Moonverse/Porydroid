# PoryBattle UNIFICADO

1. **Entrega final completa** (kits, E1–E3, A/B/C, tests, informes, estado).
2. **Plugin Porydroid 0.3.0** → `porydroid_plugin/porybattle/`
3. **Extensiones** (EXP v2, EVs>510, fast, AI, snapshot) en `node_extensions/` y `entregas/integracion/lib/`
4. **Contratos** → `contratos_porydroid/`
5. **Driver** → `vendor/porybattle_rom/` (también `kit/porybattle_rom/`)

## Montar en Porydroid
```bash
cp -a porydroid_plugin/porybattle  /ruta/Porydroid/porydroid/plugins/
cp -a vendor /ruta/Porydroid/vendor
cp contratos_porydroid/compat.json /ruta/Porydroid/contratos/compat.json
```

## ROM Codespace
`TRE_ROM`, `TRE_SIM`, `PORYBATTLE_DRIVER` (este vendor o kit/porybattle_rom/driver.js).

Ranker NN no incluido.
