"""Lanzador de escritorio: sirve la app en localhost y la abre en el navegador.
Uso: python3 iniciar_pc.py   (Ctrl+C para cerrar)
Desde el navegador (Chrome/Edge) se puede instalar como aplicación de escritorio."""
import functools, http.server, os, socketserver, threading, webbrowser

PORT = int(os.environ.get("TRE_PORT", "8765"))
DIR = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".js": "text/javascript"}

    def log_message(self, *args):
        pass


with socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=DIR)) as httpd:
    url = f"http://localhost:{PORT}/"
    print("Simulador TRE en", url)
    threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    httpd.serve_forever()
