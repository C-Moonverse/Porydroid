# Plan de trabajo — Porydroid base (gráfico e información)

## Kit y alcance
- Kit: `Kit_Porydroid` (aplicación completa, plugins sin instalar).
- Puede tocar: `porydroid/` — la navegación, las pantallas, la Dex, la calculadora, el índice compartido y la sección "Módulos".
- No puede tocar la lógica de los plugins (`plugins/analisis`, `plugins/ranker`, `plugins/porybattle`, `plugins/maestro`, `gerente/`).
- Verificación: `python3 integracion/instalar.py porydroid` y luego `python3 integracion/test_integracion.py`.

## Estado de partida (verificado)
- La base todavía contiene copias de los módulos de Analista-Y, Ranker-X y Gerente. Funcionan porque se copiaron, no se movieron.
- **Bug conocido:** `/api/analyze` devuelve `analyst_error: No module named core.ranker` y no devuelve veredicto. Origen: `analyst.py` importa `ranker`. Lo corrige Analista-Y; aquí solo se hace que la base muestre "módulo no instalado" en lugar de un error crudo.
- El índice compartido ya es el store TREGuia. Pruebas de sets 13/13, Dex 41/41 y 5/5.
- Editor de sets: la **lógica** (validación, mapeo, filtro de movimientos) pasó a `Kit_Analisis`. La base solo conserva la parte gráfica. Pruebas de la lógica: 11/11 en el kit de Analista-Y.

## Tareas (en orden)
### P1. Navegación por módulos instalados
- La barra lateral muestra solo las funciones de los módulos instalados.
- Sección extra "Módulos" en la barra: lista de plugins con estado (instalado, no instalado, versión, dependencias) y botones instalar / desinstalar / activar. El botón lo implementa Gerente-Z; aquí solo se consume su API.
- Criterio: con ningún plugin instalado la app abre, muestra Dex y calculadora, y la sección "Módulos" lista los cuatro plugins como no instalados.

### P2. Estados "módulo no instalado" en las pantallas
- Cada pantalla que depende de un plugin muestra un aviso con botón "Instalar módulo" en lugar de un error.
- Criterio: ninguna pantalla muestra un error técnico (como `No module named`) al usuario.

### P3. Editor de sets, parte gráfica
- Sliders EVs (0–252, total ≤510) e IVs (0–31), naturaleza con +/−, nivel 1–150, selector de movimientos, habilidad, objeto.
- La validación la hace Analista-Y. Mientras no esté instalado, el editor se muestra en modo lectura con el aviso de P2.
- Criterio: con Analista-Y instalado, un set inválido no se puede guardar. 🔒 Requiere navegador.

### P4. Retirar las copias de los módulos de la base
- Solo después de que Gerente-Z instale y active cada plugin.
- Criterio: la base arranca y pasa sus pruebas sin el código de Analista-Y, Ranker-X ni Gerente.

### P5. Mejoras de la Dex y la calculadora
- La Dex se queda en la base y se mejora. A futuro: categorías de asistencia (tabla de tipos, naturalezas, etc.), con datos del índice compartido.
- Criterio: a definir por el coordinador.

### P6. Empaquetado
- Decisión pendiente sobre plataforma (ver PLAN_GENERAL). No bloquea P1–P5.

## Pruebas para entregar
- `python3 integracion/test_integracion.py` y las pruebas de la base.
- P1–P3: checklist de navegador, marcado en el HANDOFF.

## Entrega
`Porydroid_v<x.y.z>.zip` + `HANDOFF_porydroid.md`.
