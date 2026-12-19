# Plan general — Porydroid (y sus plugins)

## Arquitectura
| Paquete | Qué es | Dónde vive la lógica | Kit |
|---|---|---|---|
| **Porydroid base** | Capa gráfica e información: navegación, Dex, calculadora, índice compartido (especies, movimientos, naturalezas, habilidades, objetos). Sección "Módulos" para instalar/desinstalar. | Base | Kit_Porydroid |
| **Gerente-Z** | Gestor de plugins: registro, instalación, desinstalación, activación, dependencias. Se integra en la base al final. | Gerente | Kit_Gerente |
| **Analista-Y** | Lógica del simulador simple (SE, OUT, THR, CLEAN), análisis individual, team builder, jefes, validación de sets. | Analisis | Kit_Analisis |
| **Ranker-X** | Análisis competitivo propio: roles, spreads, cobertura, evaluación con criterio de competitivo. | Ranker | Kit_Ranker |
| **PoryBattle** | Motor de combate y su lector. | PoryBattle | Kit_PoryBattle |
| **Maestro-&** | Análisis post-combate de decisiones desde el log. | Maestro | Kit_Maestro |

Regla: **el gráfico vive en la base, la lógica en el plugin**. Si un plugin no está instalado, su función no aparece en la barra lateral; la sección "Módulos" muestra su estado y el botón de instalar.

## Reglas para todas las instancias
1. Cada instancia trabaja SOLO en su paquete o kit.
2. **Ningún plugin importa otro plugin.** Se comunican por `host.module(id)` y por los contratos de `contratos/INTERFACES.md`. Si Analista-Y necesita algo de Ranker-X, se pide por contrato, no por import.
3. Las interfaces se congelan por versión en `contratos/compat.json`. Cambiar una exige subir versión y anotarlo en `HANDOFF_<paquete>.md`.
4. **Copiar, no mover, hasta que Gerente-Z esté integrado.** La base sigue usando los módulos; retirar las copias de la base solo cuando el paquete correspondiente tenga su instalador funcionando.
5. Versión: `VERSION` del paquete. Compatible = MINOR/PATCH; rompe interfaz = MAJOR.
6. Entregas: zip del kit + `HANDOFF_<paquete>.md`. Un kit se verifica desde una descompresión limpia.
7. Prohibido: aserciones trivialmente verdaderas o `or True`. Lo no verificado se marca **PENDIENTE**, nunca aprobado.
8. Lo que requiera navegador o dispositivo se marca 🔒 y se deja a un checklist humano.

## Decisiones abiertas (requieren al coordinador)
1. **Cobertura de equipo.** `team_builder` usa `spreads` (de Ranker-X). Propuesta: las funciones de cobertura por tipo que no son opinión competitiva se mueven a la base como utilidad compartida; Ranker-X conserva la parte de roles y spreads. Decidir antes de cerrar Analista-Y.
2. **`pokemon.py` (1183 líneas).** Lo usan simulador, analista y la base. Propuesta: queda en la base como modelo compartido. Pendiente de confirmar.
3. **`maestro.py` (coach legacy, 209 líneas) en la base.** Se solapa con Maestro-&. Propuesta: retirarlo de la base o pasarlo al kit de Maestro-&.
4. **Datos legacy en la base:** `pokedex_es_norm.json` (2.2 MB) y `showdown_learnsets_compact.json` (3.2 MB) no se usan en la ruta TRE. Propuesta: retirarlos tras confirmar.
5. **Paldea en `movepools_tre.json`** (7.4 MB). Sigue pendiente.
6. **Plataforma final** (web local, PC portable o APK): decide el tamaño de los paquetes, pero no bloquea el desarrollo de los plugins.

## Entrega del coordinador
1. Recibir cada kit y su `HANDOFF`.
2. Integrar Gerente-Z en la base.
3. Instalar los plugins y ejecutar `integracion/test_integracion.py`.
4. Solo después, retirar las copias de la base.
