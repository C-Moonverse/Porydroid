# Porydroid 3 — v1.0.0

Calculadora / team builder **local** para el metagame hard de **Pokémon Team Rocket Edition**.

## En el teléfono (recomendado)

### Opción A — APK (GitHub Actions)
1. Sube este repo a GitHub.
2. Actions → **Build APK** → Run workflow.
3. Descarga el artefacto `porydroid3-apk`.
4. Instala el APK: al abrir, arranca el servidor interno y muestra la UI en **WebView** (o el navegador del sistema si el WebView falla).

### Opción B — Pydroid 3
```text
python main_app.py
```
Eso levanta el servidor y abre el navegador a `http://127.0.0.1:8765/`.  
**No hace falta** usar otra app de “servidor web”.

Solo terminal:
```text
python main.py
```

Solo servidor (y abres tú el navegador):
```text
python webapp.py
```

## En PC
```bash
python main_app.py    # servidor + navegador
python main.py        # CLI
python webapp.py      # solo servidor
```

## Qué incluye 1.0
- Motor de simulación por equipos + clima/terreno
- Battle AI heurística + muestra 6v6
- Persistencia (builds, equipos, recientes, último análisis)
- GUI web embebida (`web/`) + API local
- Launcher Android (`android_launcher.py` / `main_app.py`)
- `buildozer.spec` + workflow GitHub para APK

## Estructura
```
main_app.py           entry unificado (APK / auto)
android_launcher.py   servidor + WebView / navegador
webapp.py             HTTP API + estáticos
web/index.html        interfaz
main.py               CLI
core/                 motor, AI, persistencia
data/                 dex, hard, items
saves/                datos de usuario
.github/workflows/    build APK
buildozer.spec
```

## Notas APK
- El WebView carga `http://127.0.0.1:<puerto>/` **dentro** de la app.
- Si el WebView no está disponible, se abre el navegador del sistema a la misma URL.
- El proceso Python debe seguir vivo; por eso la UI va unida al launcher.

## Licencia / uso
Proyecto fan para uso personal y del foro TRE. No afiliado a Nintendo/Game Freak/CREATURES.
