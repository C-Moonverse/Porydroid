# porybattle
Paquete independiente. Versión en VERSION. Interfaces en ../contratos/INTERFACES.md.
Pruebas: `python3 tests/test_engine.py`
Instalación en Porydroid: `python3 ../integracion/instalar.py <ruta_porydroid>`

Interfaz web independiente:
```bash
python3 webapp.py 8766
```
Abre `http://127.0.0.1:8766/`. El servidor usa el motor PoryBattle directamente,
sin depender de la webapp de Porydroid.
