# Plan de trabajo — Porydroid 1.0.0 (núcleo, host, interfaz, servidor)

## Kit y alcance
- Kit: `Kit_Porydroid_v1.0.0.zip` (aplicación completa, sin copias instaladas de plugins).
- Puede tocar: `porydroid/` (no `porydroid/plugins/`, que es instalación).
- No puede tocar: `porybattle/`, `maestro/`. Se actualizan reinstalando, no a mano.
- Arranque de prueba: `python3 integracion/instalar.py porydroid` y luego `cd porydroid && python3 webapp.py 8800`.

## Estado de partida
- Pruebas: sets 13/13, Dex 41/41 y 5/5, integrador 13/13.
- Servidor probado con plugins instalados: batalla, log, análisis, validación de sets.
- Pendiente: toda la interfaz de A1, A2 y A3.

## Tareas (en orden)
### P1. Editor visual de sets (A1)
- Sliders EVs (0–252 por stat, total ≤510) e IVs (0–31), con total visible.
- Naturaleza (25, de `natures_tre.json`) con marca de +/−.
- Nivel 1–150.
- Selector de 4 movimientos filtrado por learnset (`/api/tre/mon`), sin repetidos.
- Habilidad y objeto desde el store.
- Botón "Validar" → `POST /api/set/validate`; mostrar errores y avisos.
- Importar/exportar Showdown → `/api/set/from_showdown` y `/api/set/to_showdown`.
- Criterio: un set inválido no se puede guardar; cada error de la validación se ve en pantalla; ida y vuelta Showdown desde la interfaz.

### P2. Pantalla de batalla ampliada (A2)
- Vista dentro de Porydroid, sin lógica de combate en el cliente.
- Consume `/api/battle/start|step|autoplay|log`.
- Muestra HP, eventos del turno y log.
- Criterio: una batalla se juega de principio a fin desde la interfaz sin errores en consola.

### P3. Control de velocidad (A3)
- Selector 1x / 2x / 4x: solo cambia el retardo de animación.
- "Saltar al final" → `/api/battle/autoplay`.
- Criterio: a 4x y al saltar no se pierden eventos (mismo número de turnos que el log).

### P4. Panel de Maestro-& (después de P2)
- Tras la batalla: `POST /api/maestro/analyze`. Muestra precisión media, decisiones, turnos clave y perfil activo.
- Criterio: el panel muestra exactamente lo que devuelve la API, sin recalcular.

### P5. Decisiones pendientes (cuando el coordinador las confirme)
- Slugs o nombres en español en el contrato de sets.
- Excluir Paldea de `movepools_tre.json` (reduciría el kit en ≈7 MB).
- Restaurar el Ranker legacy (B1) junto con B2.

### P6. APK (E)
- Revisar `BUILD_APK.md` y `docs_COMPILAR_APK.md`.
- Build local con buildozer o por CI. Ninguno se ha ejecutado todavía.

## Pruebas para entregar
- `python3 integracion/test_integracion.py` → 13/13.
- Para P1–P4: checklist de navegador (se entrega marcado en el HANDOFF).

## Entrega
`Porydroid_v<x.y.z>.zip` + `HANDOFF_porydroid.md`.
