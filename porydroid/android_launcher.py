#!/usr/bin/env python3
"""
Porydroid – launcher móvil / escritorio

Problema típico de la pantalla negra:
  - WebView nativo “parece” abrir pero el servidor aún no responde
  - Kivy deja una ventana negra y tapa todo
  - En Pydroid NO hay WebView fiable vía pyjnius como en un APK p4a

Estrategia:
  1. Arrancar servidor (0.0.0.0) y ESPERAR /api/health
  2. En Android: Intent VIEW al navegador del sistema (Chrome/WebView del OS)
  3. Fallback Kivy SOLO como cartel con botón “Abrir” (fondo no negro)
  4. WebView embebido solo si pyjnius + Activity reales funcionan
"""

from __future__ import annotations

import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

VERSION = "1.0.1"
DEFAULT_PORT = 8765


def _start_backend(port: int = DEFAULT_PORT):
    from webapp import start_server_in_thread
    thread, bound, url, httpd = start_server_in_thread(host="0.0.0.0", port=port)
    return thread, bound, url, httpd


def wait_for_server(url: str, tries: int = 40, delay: float = 0.15) -> bool:
    """Espera a que /api/health responda. Evita WebView/navegador en negro."""
    health = url.rstrip("/") + "/api/health"
    for i in range(tries):
        try:
            with urllib.request.urlopen(health, timeout=0.8) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(delay)
    return False


def open_android_intent(url: str) -> bool:
    """Abre la URL en el navegador del sistema (más fiable que WebView propio)."""
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        activity = PythonActivity.mActivity
        intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        activity.startActivity(intent)
        return True
    except Exception as e:
        print("Intent browser error:", e)
        return False


def open_android_webview(url: str) -> bool:
    """WebView a pantalla completa. Solo en APK python-for-android real."""
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread  # type: ignore
    except Exception as e:
        print("Sin pyjnius/android.runnable:", e)
        return False

    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        WebView = autoclass("android.webkit.WebView")
        WebViewClient = autoclass("android.webkit.WebViewClient")
        activity = PythonActivity.mActivity
        if activity is None:
            return False
    except Exception as e:
        print("Activity no disponible:", e)
        return False

    ok = {"v": False}

    @run_on_ui_thread
    def _show():
        try:
            web = WebView(activity)
            settings = web.getSettings()
            settings.setJavaScriptEnabled(True)
            settings.setDomStorageEnabled(True)
            settings.setLoadWithOverviewMode(True)
            settings.setUseWideViewPort(True)
            settings.setAllowFileAccess(True)
            try:
                settings.setMixedContentMode(0)
            except Exception:
                pass
            try:
                # Android 9+ a veces bloquea cleartext; forzar si existe API
                settings.setBlockNetworkLoads(False)
            except Exception:
                pass
            web.setWebViewClient(WebViewClient())
            web.setBackgroundColor(0xFF0A0E14)  # no negro puro sin contenido
            web.loadUrl(url)
            activity.setContentView(web)
            ok["v"] = True
        except Exception as e:
            print("WebView UI error:", e)
            ok["v"] = False

    try:
        _show()
        time.sleep(0.4)
        return bool(ok["v"])
    except Exception as e:
        print("WebView error:", e)
        return False


def open_system_browser(url: str) -> bool:
    try:
        import webbrowser
        return bool(webbrowser.open(url))
    except Exception:
        return False


def open_kivy_shell(url: str) -> bool:
    """Cartel claro (no pantalla negra) + botón para abrir el navegador."""
    try:
        from kivy.app import App
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.button import Button
        from kivy.uix.label import Label
        from kivy.clock import Clock
        from kivy.core.window import Window
    except Exception as e:
        print("Kivy no disponible:", e)
        return False

    # Fondo oscuro estilo app, texto legible
    try:
        Window.clearcolor = (0.06, 0.08, 0.12, 1)
    except Exception:
        pass

    class PorydroidApp(App):
        title = "Porydroid"

        def build(self):
            root = BoxLayout(orientation="vertical", padding=20, spacing=14)
            root.add_widget(Label(
                text=f"[b]Porydroid[/b]  v{VERSION}",
                markup=True,
                font_size="22sp",
                size_hint_y=None,
                height=40,
                color=(0.9, 0.95, 1, 1),
            ))
            root.add_widget(Label(
                text=(
                    "Servidor local activo.\n"
                    "Si ves esta pantalla, pulsa el botón\n"
                    "para abrir la interfaz en el navegador."
                ),
                font_size="16sp",
                color=(0.75, 0.82, 0.9, 1),
            ))
            self.status = Label(
                text=url,
                font_size="15sp",
                color=(0.4, 0.85, 0.85, 1),
                size_hint_y=None,
                height=36,
            )
            root.add_widget(self.status)

            btn = Button(
                text="Abrir interfaz",
                size_hint_y=None,
                height=52,
                background_color=(0.35, 0.25, 0.55, 1),
            )
            btn.bind(on_press=lambda *_: self._open())
            root.add_widget(btn)

            btn2 = Button(
                text="Copiar URL / reintentar",
                size_hint_y=None,
                height=48,
                background_color=(0.2, 0.25, 0.35, 1),
            )
            btn2.bind(on_press=lambda *_: self._open())
            root.add_widget(btn2)

            self.info = Label(
                text="Abriendo navegador…",
                font_size="14sp",
                color=(0.6, 0.7, 0.8, 1),
                size_hint_y=None,
                height=32,
            )
            root.add_widget(self.info)
            Clock.schedule_once(lambda *_: self._open(), 0.8)
            return root

        def _open(self):
            # Orden de fiabilidad en móvil
            if open_android_intent(url):
                self.info.text = "Navegador del sistema abierto."
                return
            if open_system_browser(url):
                self.info.text = "Navegador abierto."
                return
            if open_android_webview(url):
                self.info.text = "WebView embebido activo."
                return
            self.info.text = "Abre manualmente:\n" + url

    PorydroidApp().run()
    return True


def main():
    print(f"Porydroid v{VERSION} – launcher")
    try:
        thread, port, url, httpd = _start_backend(DEFAULT_PORT)
    except Exception as e:
        print("No se pudo iniciar el servidor:", e)
        import traceback
        traceback.print_exc()
        sys.exit(1)

    print(f"Servidor enlazado. URL: {url}")
    print("Esperando /api/health …")
    if not wait_for_server(url):
        print("AVISO: el servidor no respondió a tiempo.")
        print("Prueba en el navegador del mismo dispositivo:")
        print(f"  {url}")
    else:
        print("Health OK.")

    # 1) Intent del sistema (Android) — evita pantalla negra del WebView propio
    if open_android_intent(url):
        print("Intent del navegador lanzado.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        return

    # 2) Navegador estándar (escritorio / algunos Android)
    if open_system_browser(url):
        print("Navegador abierto. Deja este proceso en marcha.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("Cerrado.")
        return

    # 3) Shell Kivy con botón (nunca dejar solo negro)
    if open_kivy_shell(url):
        return

    # 4) Último recurso: WebView embebido
    if open_android_webview(url):
        print("WebView embebido.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        return

    print("No se pudo abrir la UI automáticamente.")
    print(f"Abre MANUALMENTE en el navegador de ESTE teléfono:\n  {url}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
