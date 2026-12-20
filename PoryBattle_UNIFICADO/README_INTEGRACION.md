# Integración PoryBattle → Porydroid (beta)

## Qué es
Capa **0.3.0** del plugin `porybattle` para copiar sobre un árbol Porydroid:

- Motor **Python** (siempre): `engine:porybattle`
- Motor **ROM** (opcional): `engine:porybattle_rom` vía puente E2 (Node)
- Extensiones de la sesión (EXP v2, EVs>510, fast, AI policy, snapshot) en `node_extensions/`
- **Ranker NN: no incluido** (último de la beta, aparte)

## Instalación
Desde la raíz de Porydroid (la que tiene `porydroid/plugins/`):

```bash
# 1) Sustituir / fusionar plugin
cp -a Porydroid_PoryBattle_beta/porydroid/plugins/porybattle \
      porydroid/plugins/

# 2) Vendor del driver (referencia)
mkdir -p vendor
cp -a Porydroid_PoryBattle_beta/vendor/porybattle_rom vendor/

# 3) Contratos
cp Porydroid_PoryBattle_beta/contratos/compat.json contratos/compat.json
```

## Codespace (modo ROM)
```bash
export TRE_ROM=/ruta/PkmnTeamRocket.gba
export TRE_SIM=/ruta/simulador-tre
export PORYBATTLE_DRIVER=$PWD/vendor/porybattle_rom/driver.js
# Node en PATH
```

## Comprobar import
```bash
cd porydroid/plugins/porybattle
python3 -c "import plugin; print(plugin.capabilities())"
```

## Uso host
```python
host.register...  # discover_and_load
host.engines["porybattle"](battle_input, publish)
host.engines["porybattle_rom"](battle_input, publish)  # si TRE_* ok
```
