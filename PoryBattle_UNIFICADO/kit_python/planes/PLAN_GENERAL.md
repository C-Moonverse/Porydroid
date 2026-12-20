# Plan general — Porydroid × PoryBattle × Maestro-&

## Qué recibe cada instancia
| Instancia | Kit | Tamaño aprox. | Puede modificar | Verificación para entregar |
|---|---|---|---|---|
| Porydroid | Kit_Porydroid_v1.0.0 | 72 MB (≈20 MB zip) | porydroid/ (no plugins/) | `python3 integracion/test_integracion.py` → 13/13 |
| PoryBattle | Kit_PoryBattle_v0.2.0 | 11 MB (≈1 MB zip) | porybattle/ | `python3 porybattle/tests/test_engine.py` y `test_analitica.py` |
| Maestro-& | Kit_Maestro_v0.2.0 | 11 MB (≈1 MB zip) | maestro/ | `python3 maestro/tests/test_maestro.py` |

Cada kit trae `planes/` (este conjunto), `contratos/INTERFACES.md`, `integracion/` y `README_KIT.md`.
Si una instancia necesita algo fuera de su kit, lo pide al coordinador: no lo copia a mano desde otro paquete.

## Reglas para todas las instancias
1. Cada instancia trabaja SOLO en su paquete. No editar otro paquete.
2. Las interfaces están en `contratos/INTERFACES.md`. Cambiar una interfaz exige:
   a) subir la versión en `contratos/compat.json`,
   b) anotarlo en `HANDOFF_<paquete>.md`,
   c) avisar a la instancia afectada.
3. Versión: `VERSION` del paquete. Cambio compatible = PATCH/MINOR; cambio que rompe una interfaz = MAJOR.
4. Antes de entregar, ejecutar las pruebas de su kit (tabla de arriba).
5. Entrega: zip del paquete + `HANDOFF_<paquete>.md` (qué cambió, qué probó, qué queda).
6. Prohibido: `or True`, aserciones trivialmente verdaderas, o marcar como hecho algo que no se ejecutó.
7. Lo que requiera navegador o dispositivo se marca 🔒 y se deja a una prueba humana con checklist.

## Orden de dependencias
- Porydroid (interfaz) depende de la API de PoryBattle y de Maestro-& ya estables. Se congelan antes de su bloque A2.
- Maestro-& depende del formato de log de PoryBattle (v1, congelado).
- PoryBattle depende solo de los datos TREGuia y del núcleo de Porydroid, ya incluidos en su kit.

## Entrega final del coordinador
1. Recibir `HANDOFF_*` y los zips de cada paquete.
2. Reemplazar cada paquete en el workspace y `python3 integracion/instalar.py`.
3. `python3 integracion/test_integracion.py` debe dar 13/13.
