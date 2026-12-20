"""Prueba de la app en Chrome headless: escritorio (teclado) y móvil (táctil).
Uso: python3 tests/browser_test.py ruta/PkmnTeamRocket.gba carpeta_capturas/"""
import functools
import http.server
import os
import socketserver
import sys
import threading
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROM, OUT = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(OUT, exist_ok=True)

PLAYER = """Tiburón (Garchomp) @ Restos
Habilidad: Piel Tosca
Nivel: 100
EVs: 252 Atk / 4 SpD / 252 Spe
Jolly Nature
- Terremoto
- Garra Dragón"""
ENEMY = "Pikachu\nNivel: 40\n- Impactrueno\n\nGyarados\nNivel: 40\n- Cascada"


class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm"}

    def log_message(self, *a):
        pass


srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(H, directory=os.path.join(ROOT, "app")))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_address[1]}/"


def load(page, errors):
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL)
    page.set_input_files("#rom-input", ROM)
    page.wait_for_selector("#view-setup:not([hidden])", timeout=30000)
    for side, text in (("player", PLAYER), ("enemy", ENEMY)):
        page.click(f".team[data-side={side}] .import")
        page.fill(f".team[data-side={side}] textarea", text)
        page.click(f".team[data-side={side}] .apply")
    assert page.locator(".team[data-side=enemy] .mon").count() == 2


def wait_frames(page, ms):
    page.wait_for_timeout(ms)


def desktop(p):
    errors = []
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    page = b.new_page(viewport={"width": 1280, "height": 860})
    load(page, errors)
    page.select_option("#difficulty", "normal")
    page.screenshot(path=f"{OUT}/1_pc_equipos.png", full_page=False)
    page.click("#btn-start")
    page.wait_for_selector("#view-battle:not([hidden])")
    wait_frames(page, 4000)
    page.keyboard.press("x")              # pasar "¡A luchar contra…!"
    wait_frames(page, 9000)               # hasta el menú de acción
    page.keyboard.down("ArrowRight"); wait_frames(page, 150); page.keyboard.up("ArrowRight")
    wait_frames(page, 300)
    page.keyboard.down("x"); wait_frames(page, 150); page.keyboard.up("x")   # MOCHILA bloqueada
    wait_frames(page, 1500)
    page.screenshot(path=f"{OUT}/2_pc_mochila_bloqueada.png")
    page.keyboard.down("ArrowLeft"); wait_frames(page, 150); page.keyboard.up("ArrowLeft")
    t0 = time.time()
    while page.locator("#summary").is_hidden() and time.time() - t0 < 120:
        page.keyboard.down("x"); wait_frames(page, 120); page.keyboard.up("x"); wait_frames(page, 380)
    page.screenshot(path=f"{OUT}/3_pc_resumen.png", full_page=True)
    result = page.locator("#summary h2").inner_text() if page.locator("#summary").is_visible() else "SIN RESULTADO"
    # Reiniciar y Editar
    page.click("#btn-restart"); wait_frames(page, 500)
    assert page.locator("#summary").is_hidden()
    page.click("#btn-edit"); assert page.locator("#view-setup").is_visible()
    # cláusulas: competitivo con Garchomp en Velo Arena debe fallar
    page.click(".team[data-side=player] .import")
    page.fill(".team[data-side=player] textarea", "Garchomp\n- Terremoto")
    page.click(".team[data-side=player] .apply")
    page.select_option("#difficulty", "competitivo")
    page.click("#btn-start")
    clause = page.locator("#setup-msg").inner_text()
    b.close()
    return result, clause, errors


def mobile(p):
    errors = []
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    load(page, errors)
    page.select_option("#format", "1")
    page.screenshot(path=f"{OUT}/4_movil_equipos.png")
    page.click("#btn-start")
    page.wait_for_selector("#view-battle:not([hidden])")
    assert page.locator("#pad").is_visible(), "botonera táctil no visible"
    wait_frames(page, 4000)
    page.tap("#pad .a")
    wait_frames(page, 6000)
    page.screenshot(path=f"{OUT}/5_movil_combate.png")
    page.set_viewport_size({"width": 844, "height": 390})
    wait_frames(page, 500)
    page.screenshot(path=f"{OUT}/6_movil_horizontal.png")
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#btn-edit")
    page.screenshot(path=f"{OUT}/7_movil_equipos.png")
    ctx.close(); b.close()
    return errors


with sync_playwright() as p:
    res, clause, e1 = desktop(p)
    e2 = mobile(p)
print("resultado:", res)
print("cláusula:", clause)
print("errores consola:", e1 + e2 or "ninguno")
srv.shutdown()
