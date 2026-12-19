# T5 — Verificación. Resultados

## Comprobado automáticamente (API, sin navegador)
- verify_dex: capturas 41/41, JSON de usuario 5/5 — PASA
- audit_bosses: 0 pendientes en especies, movimientos, habilidades y objetos — PASA
- Dex Salamence: 95/135/80/110/80/100, tipos Dragon/Flying, habilidades Intimidate/Moxie — PASA
- Showdown export/import, validación de movimientos, rutas vivas 200 — PASA (ver sesión anterior)
- Build APK: NO comprobado (no hay Docker ni Buildozer aquí). Cambios en buildozer.spec y en el workflow pendientes de prueba real.

## Pendiente: solo el usuario, en dispositivo (no hay navegador en el entorno)
1. Ranker: cargar especie, añadir movimientos, validar, analizar. Cobertura con tipos correctos.
2. Dex: forma Mega o regional (por ejemplo Weezing-Galar). Salamence debe mostrar 95/135/80/110/80/100.
3. Jefes: elegir temporada y ver el equipo.
4. PDF de un análisis real (reportlab).
5. Showdown: exportar un set e importarlo de vuelta.
6. Build APK con las correcciones de buildozer.spec y del workflow.
