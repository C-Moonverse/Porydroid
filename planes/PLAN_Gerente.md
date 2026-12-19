# Plan de trabajo — Gerente-Z (gestor de plugins)

## Kit y alcance
- Kit: `Kit_Gerente` (gerente/ + núcleo base + host de plugins).
- Puede tocar: `gerente/` y `core/plugins/` (el host y el esquema de eventos, en coordinación con Porydroid).
- Responsable de instalar, desinstalar, activar y resolver dependencias de los plugins.

## Estado de partida (verificado)
- El host ya descubre plugins por `plugin.json` + `plugin.py` y expone `host.module(id)`.
- El esquema de eventos valida eventos reales (2 pruebas aprobadas).
- **Orquestador legacy** (`gerente_orquestador_legacy.py`): no importa. Usa importaciones relativas y llama a `analyst` y `ranker` directamente. Hay que reescribirlo sobre `host.module()`.

## Tareas (en orden)
### G1. Reescribir el orquestador legacy sobre el host
- Sin importar otros plugins por nombre. Llama a las APIs por `host.module()`.
- Criterio: la prueba "orquestador importa" pasa.

### G2. Registro de plugins
- Estado por plugin: instalado, no instalado, activo, versión, dependencias satisfechas.
- Criterio: la API lista los cuatro plugins con su estado correcto.

### G3. Instalación y desinstalación desde paquetes comprimidos
- Los plugins vienen empaquetados dentro de la app. Gerente-Z descomprime, verifica el manifiesto y registra. La desinstalación borra y deja la base intacta.
- Criterio: instalar y desinstalar un plugin de prueba deja el registro y el disco como estaban.

### G4. Checklist de instalación
- Como un instalador de PC: el usuario elige qué módulos instalar. Gerente-Z expone la lista, la base la dibuja (coordinado con P1 de Porydroid).
- Criterio: la selección se aplica y persiste.

### G5. Dependencias
- Si un plugin requiere otro, Gerente-Z avisa y ofrece instalarlo. Un plugin nunca se activa con dependencias faltantes.
- Criterio: caso de prueba con dependencia faltante.

### G6. Fusión futura
- Cuando cada Gerente-Z se fusione en una instancia de integración, este plan debe dejar archivos de estado (registro, reglas, changelog). La fusión se hace sobre esos archivos.

## Pruebas para entregar
- `python3 tests/test_smoke.py` sin fallos.

## Entrega
`Gerente_v<x.y.z>.zip` + `HANDOFF_gerente.md`.
