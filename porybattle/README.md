# porybattle
Paquete independiente. Versión en VERSION. Interfaces en ../contratos/INTERFACES.md.
Pruebas: `python3 tests/test_engine.py`
Instalación en Porydroid: `python3 ../integracion/instalar.py <ruta_porydroid>`

Incluye el motor Python 0.3 y el motor ROM opcional `porybattle_rom`.
El modo ROM necesita Node, `TRE_ROM`, `TRE_SIM` y el conductor instalado en
`vendor/porybattle_rom/driver.js`. `PORYBATTLE_DRIVER` permite seleccionar otro conductor.
Las extensiones Node de la ROM están en `node_extensions/`.

Interfaz web independiente:
```bash
python3 webapp.py 8766
```
Abre `http://127.0.0.1:8766/`. El servidor usa el motor PoryBattle directamente,
sin depender de la webapp de Porydroid.
