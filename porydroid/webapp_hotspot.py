#!/usr/bin/env python3
"""
Porydroid – servidor para Zona Wi‑Fi (hotspot)

Uso en Pydroid 3 (teléfono HOST):
  1. Activa Zona Wi‑Fi / hotspot en este móvil.
  2. Ejecuta este archivo:  python webapp_hotspot.py
  3. En el otro móvil, conéctate a esa zona Wi‑Fi.
  4. Abre en el navegador la URL que se imprime (http://IP:puerto/).

Escucha en 0.0.0.0 para aceptar conexiones de otros dispositivos
de la misma red (hotspot o Wi‑Fi del router).
"""

from __future__ import annotations

import socket
import sys
from http.server import ThreadingHTTPServer

# Reutiliza el mismo Handler y rutas que webapp.py
from webapp import Handler


def _private_ipv4() -> list[str]:
    """IPs IPv4 privadas de este dispositivo (candidatas para el otro móvil)."""
    found: list[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and ip not in found:
                found.append(ip)
    except Exception:
        pass

    # Truco UDP: no envía datos reales; solo elige interfaz de salida
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.3)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127.") and ip not in found:
            found.insert(0, ip)
    except Exception:
        pass

    # Interfaces típicas de hotspot Android (por si getaddrinfo no las lista)
    for guess in ("192.168.43.1", "192.168.137.1", "192.168.1.1", "192.168.0.1"):
        if guess not in found:
            # no las añadimos como “detectadas”; solo se muestran como pista aparte
            pass

    return found


def _looks_like_hotspot(ip: str) -> bool:
    return ip.startswith("192.168.43.") or ip.startswith("192.168.137.")


def main() -> None:
    host = "0.0.0.0"
    port = 8765
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("Uso: python webapp_hotspot.py [puerto]")
            sys.exit(1)

    httpd = None
    last_err = None
    for candidate in (port, port + 1, port + 2, 8787, 8888, 8080):
        try:
            httpd = ThreadingHTTPServer((host, candidate), Handler)
            try:
                httpd.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            except Exception:
                pass
            port = candidate
            break
        except OSError as e:
            last_err = e
            httpd = None

    if httpd is None:
        print("No se pudo abrir un puerto:", last_err)
        print("Cierra otra instancia o prueba: python webapp_hotspot.py 8790")
        sys.exit(1)

    ips = _private_ipv4()
    hotspot_ips = [ip for ip in ips if _looks_like_hotspot(ip)]
    other_ips = [ip for ip in ips if ip not in hotspot_ips]

    print("=" * 56)
    print("  PORYDROID – Modo Zona Wi‑Fi / red local")
    print("  Deja ESTA ventana abierta (es el servidor).")
    print("=" * 56)
    print()
    print("  En ESTE móvil (host):")
    print(f"    http://127.0.0.1:{port}/")
    print()

    if hotspot_ips:
        print("  Desde OTRO móvil conectado a tu Zona Wi‑Fi:")
        for ip in hotspot_ips:
            print(f"    http://{ip}:{port}/")
    elif other_ips:
        print("  Desde OTRO dispositivo en la misma red:")
        for ip in other_ips:
            print(f"    http://{ip}:{port}/")
        print()
        print("  Si usas Zona Wi‑Fi y no aparece 192.168.43.x, prueba:")
        print(f"    http://192.168.43.1:{port}/")
        print(f"    http://192.168.137.1:{port}/")
    else:
        print("  No se detectó IP de red. Con Zona Wi‑Fi activa prueba:")
        print(f"    http://192.168.43.1:{port}/")
        print(f"    http://192.168.137.1:{port}/")

    print()
    print("  Pasos rápidos:")
    print("  1) Este móvil: Zona Wi‑Fi ON + este script corriendo.")
    print("  2) Otro móvil: conectarse a esa zona Wi‑Fi.")
    print("  3) Otro móvil: abrir en Chrome la URL http://IP:puerto/")
    print("  4) No bloquees la pantalla del host (Android puede pausar Pydroid).")
    print()
    print("  Ctrl+C para detener")
    print("=" * 56)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor cerrado.")


if __name__ == "__main__":
    main()
