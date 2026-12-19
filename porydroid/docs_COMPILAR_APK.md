# Tutorial completo: compilar Porydroid 3 en APK con GitHub

Versión de este documento: **1.0.0**  
(La **1.0** es cuando la GUI lleve iconos de Pokémon 8G + objetos + misc del pack *pokesprite* integrados de verdad.)

---

## 0. Qué vas a obtener

Un archivo `.apk` instalable en Android que:

1. Al abrir, arranca un servidor local **dentro** de la app.
2. Muestra la interfaz en un **WebView** (pantalla propia).
3. Si el WebView falla, intenta abrir el **navegador del sistema** a `http://127.0.0.1:PUERTO/`.

No necesitas Pydroid ni “mantener un servidor” de otra app.

---

## 1. Requisitos previos

- Cuenta en [GitHub](https://github.com)
- El ZIP del proyecto (`Porydroid3_v1.0.0.zip` / carpeta `metagame_tre`)
- PC o el mismo GitHub (todo se compila **en la nube**, no en tu móvil)

En el móvil solo instalarás el APK final.

---

## 2. Subir el proyecto a GitHub

### Opción A — Desde la web (más fácil)

1. Entra a GitHub → **New repository**
2. Nombre sugerido: `porydroid3`
3. Público o privado (da igual para Actions)
4. **No** marques “Add README” si vas a subir archivos ya hechos
5. Crea el repo
6. En la página del repo: **uploading an existing file**
7. Arrastra **todo el contenido** de la carpeta `metagame_tre`  
   (debe verse `main_app.py`, `buildozer.spec`, `webapp.py`, carpeta `core/`, `web/`, `.github/workflows/build-apk.yml`, etc.)
8. Commit: `Porydroid 3 1.0.0`

### Opción B — Con Git en PC

```bash
cd metagame_tre
git init
git add .
git commit -m "Porydroid 3 v1.0.0"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/porydroid3.git
git push -u origin main
```

### Comprueba que existen

```
.github/workflows/build-apk.yml
buildozer.spec
main_app.py
android_launcher.py
webapp.py
web/index.html
core/
data/
```

Si falta `.github/workflows/build-apk.yml`, el botón de Actions no construirá nada.

---

## 3. Lanzar la compilación (GitHub Actions)

1. En el repo → pestaña **Actions**
2. Si pide habilitar workflows → **Enable**
3. En la izquierda: **Build APK**
4. **Run workflow** → branch `main` → **Run workflow**
5. Abre el job en ejecución

### Tiempos reales

- **Primera build:** 45–90 minutos (descarga SDK, NDK, compila Python/Kivy)
- **Siguientes:** a veces menos si hay caché (no siempre)

La build puede **fallar la primera vez**. Eso es normal en Buildozer; abajo van fallos típicos.

---

## 4. Descargar el APK

Cuando el workflow esté **verde**:

1. Entra al run terminado
2. Abajo del todo → **Artifacts**
3. Descarga **porydroid3-apk**
4. Descomprime el ZIP del artefacto
5. Copia el `.apk` al móvil e instálalo  
   (permite “Instalar apps desconocidas” para el explorador de archivos / Chrome)

Nombre habitual del binario:

```
bin/porydroid3-*-debug.apk
```

Es un APK **debug** (válido para uso personal y pruebas). Para Play Store haría falta firmar release (no necesario para el foro TRE).

---

## 5. Qué hace el APK al abrirse

```
main_app.py
  └─ android_launcher.py
       ├─ arranca webapp (HTTP en 127.0.0.1)
       ├─ intenta WebView nativo (pyjnius)
       └─ si no: navegador del sistema / pantalla Kivy con botón
```

La UI es la misma `web/index.html` + API `/api/...`.

---

## 6. Fallos típicos y cómo arreglarlos

### A) “No artifact / bin/*.apk not found”

La compilación falló antes de generar el APK. Abre **logs** del job y busca `Error` o `buildozer failed`.

### B) Error de NDK / SDK / license

En `buildozer.spec` ya está:

```
android.accept_sdk_license = True
android.ndk = 25b
android.api = 31
android.minapi = 21
```

Si GitHub se queja del NDK, prueba en `buildozer.spec`:

```
android.ndk = 23b
```

o

```
android.ndk = 21e
```

Commit + vuelve a **Run workflow**.

### C) Error de dependencias Python (`requirements`)

En `buildozer.spec`:

```
requirements = python3,kivy==2.3.0,pyjnius,android
```

No añadas `flask` (no se usa). No hace falta `pillow` salvo que luego generes imágenes.

### D) App se abre y se cierra

- Mira `adb logcat` si tienes PC (filtro `python`)
- Suele ser import roto: asegúrate de que en el APK viajan `core/`, `data/*.json`, `web/`

En `buildozer.spec`:

```
source.include_exts = py,png,jpg,kv,atlas,json,html,css,js,txt,md
source.include_patterns = web/*,data/*.json,core/*.py
```

### E) WebView en blanco

El servidor no alcanzó a arrancar. El launcher espera ~0.35 s; si hace falta se puede subir.  
También prueba el botón “Abrir interfaz” si cae al shell Kivy.

### F) Tiempo de Actions agotado

Cuenta free de GitHub tiene límite de minutos. Reintenta en otro momento o usa repo privado con cuidado del cupo.

---

## 7. Probar sin APK (mientras tanto)

En **Pydroid 3**, dentro de la carpeta del proyecto:

```text
python main_app.py
```

O solo servidor:

```text
python webapp.py
```

Y en el navegador del **mismo** móvil: `http://127.0.0.1:8765/`

CLI:

```text
python main.py
```

---

## 8. Actualizar la app después de cambios

1. Cambias código en el PC / en GitHub
2. `git push` (o subes archivos)
3. Actions → **Build APK** → Run workflow otra vez
4. Instalas el APK nuevo encima (mismo `package.name = porydroid3`)

Para forzar rebuild limpia a veces ayuda (más lento):

```bash
# solo si compilas en PC Linux, no en Actions
buildozer android clean
buildozer android debug
```

En Actions cada run ya parte bastante limpio.

---

## 9. Compilar en PC Linux (opcional, avanzado)

Solo si no quieres usar GitHub:

```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool \
  pkg-config zlib1g-dev cmake libffi-dev libssl-dev
pip install "cython<3.0" buildozer virtualenv
cd metagame_tre
buildozer android debug
# APK en bin/
```

Hace falta bastante disco (~20–40 GB la primera vez con SDK/NDK).

---

## 10. Versiones: 1.0.0 vs 1.0

| Versión | Qué significa |
|---------|----------------|
| **1.0.0** | Motor + AI + GUI web + launcher APK + workflow GitHub. **Sin** pack completo de iconos en la UI. |
| **1.0** | Lo anterior + iconos **pokesprite** (Pokémon regular/8G, objetos, key items, misc) integrados en `web/static/sprites/` y usados en la GUI. |

El pack que pasaste (`pokesprite-master.zip`) es la fuente de la 1.0:

```
icons/pokemon/regular/*.png   → sprites de mons (incluye gen8)
icons/ball, evo-item, hold-item, medicine, key-item, misc, ...
```

Ruta objetivo en el proyecto:

```
web/static/sprites/pokemon/<nombre>.png
web/static/sprites/items/...
web/static/sprites/misc/...
```

Uso en la GUI (idea):

```js
function monIcon(name) {
  const slug = name.toLowerCase().replace(/ /g, '-');
  return `/static/sprites/pokemon/${slug}.png`;
}
```

Hasta que eso esté cableado en todas las listas, **no** es 1.0 de verdad.

---

## 11. Checklist rápido

- [ ] Repo con `buildozer.spec` y `.github/workflows/build-apk.yml`
- [ ] Actions habilitado
- [ ] Workflow **Build APK** terminado en verde
- [ ] Artefacto descargado e instalado
- [ ] Al abrir: se ve la UI (WebView o navegador local)
- [ ] (Para 1.0) sprites en `web/static/sprites/` y visibles en análisis/dex

---

## 12. Contacto con límites reales

- La primera build **puede fallar**; se itera el `buildozer.spec`.
- APK debug no sirve para Play Store sin firmar.
- Iconos completos suben mucho el tamaño del APK (varios MB solo de Pokémon).
- TRE es fan project: no uses marcas oficiales en listados públicos de forma que implique afiliación.

