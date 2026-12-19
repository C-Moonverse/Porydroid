# Cómo compilar el APK de Porydroid (sin que se te apague el PC)

El fallo a los ~14 minutos suele ser **falta de RAM/CPU** al compilar python-for-android + NDK.
**No compiles el APK en un portátil débil ni en Pydroid.**

## Opción recomendada: GitHub Actions (gratis)

1. Sube este proyecto a un repo de GitHub.
2. Asegúrate de que exista `.github/workflows/build-apk.yml`.
3. En GitHub: **Actions → Build APK → Run workflow**.
4. Espera 30–90 min en los servidores de GitHub (no en tu máquina).
5. Descarga el artefacto `porydroid-apk`.

## Opción local (solo si tienes ≥16 GB RAM)

```bash
# Linux recomendado
pip install buildozer cython
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip \
  autoconf libtool pkg-config zlib1g-dev libncurses5-dev \
  libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev

buildozer android debug
```

El APK queda en `bin/porydroid-*.apk`.

## Alternativa inmediata (sin APK)

En el teléfono con **Pydroid 3**:

```bash
cd carpeta_del_proyecto
python webapp.py
```

Abre la URL que imprime (ej. `http://127.0.0.1:8765`) en el navegador del teléfono.
El launcher `android_launcher.py` / `main_app.py` hace lo mismo embebido en WebView cuando el APK sí compila.

## Qué hace el APK

1. Arranca el servidor Flask/stdlib en `127.0.0.1`.
2. Abre un **WebView** a esa URL (no necesita Internet).
3. Toda la UI es la web de `web/index.html`.
