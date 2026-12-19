[app]
title = Porydroid
package.name = porydroid
package.domain = org.porydroid
source.dir = .
source.include_exts = py,png,jpg,jpeg,webp,json,html,css,js,txt,md,bin
source.exclude_dirs = tests,bin,.buildozer,.git,__pycache__,_legacy_T4,extraidos,tools,data/tre/oleada3/minis_css,data/tre/oleada3/boards
version = 1.0
# Requisitos LIGEROS — kivy solo para hostear WebView
requirements = python3,kivy==2.3.0,android,pyjnius,reportlab
orientation = portrait
fullscreen = 0
entrypoint = main_app.py

android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
android.private_storage = True

# Icono
icon.filename = assets/icon.png
presplash.filename = assets/icon.png

[buildozer]
log_level = 2
warn_on_root = 0
# En GitHub Actions usa docker/kivy recipe; no compiles NDK en PC débil
