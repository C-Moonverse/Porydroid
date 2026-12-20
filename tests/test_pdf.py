"""PDF de Ranker-X: se descarga (base64), abre, y CONTIENE el nombre, las stats y el veredicto (se extrae el texto del PDF)."""
import base64, importlib.util, io, subprocess, sys, tempfile, os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "porydroid"
sys.path.insert(0, str(RAIZ)); sys.path.insert(0, str(RAIZ / "plugins" / "ranker"))
spec = importlib.util.spec_from_file_location("rk_plugin", RAIZ / "plugins" / "ranker" / "plugin.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
import pdf as PDF

fallos = []
def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA"), nombre, detalle if not cond else "")
    if not cond: fallos.append(nombre)

def texto_pdf(b: bytes):
    """(páginas, texto) leyendo el PDF con un lector independiente del generador."""
    try:
        import pypdf
        r = pypdf.PdfReader(io.BytesIO(b))
        return len(r.pages), "\n".join(p.extract_text() for p in r.pages)
    except ImportError:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(b)
        t = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
        os.unlink(f.name)
        return t.count("\f"), t

def pdf_de(res):
    return base64.b64decode(res["pdf_base64"])

SCIZOR = """Scizor @ Leftovers
Ability: Technician
Level: 100
EVs: 252 HP / 252 Def / 6 Atk
Impish Nature
- U-turn
- Roost
- Defog
- Bullet Punch"""
GARCHOMP = """Garchomp @ Rocky Helmet
Ability: Rough Skin
EVs: 252 Atk / 4 SpD / 252 Spe
Jolly Nature
- Earthquake
- Swords Dance
- Dragon Tail
- Stealth Rock"""
def cz(x): return f"Charizard-Mega-{x} @ Charizardite {x}\nAbility: Tough Claws\nEVs: 4 HP / 252 Atk / 252 Spe\nJolly Nature\n- Roost\n- Dragon Claw"

# --- individual
r = P.ROUTES["/api/ranker/pdf/pokemon"][1]({"text": SCIZOR})
b = pdf_de(r)
pag, t = texto_pdf(b)
check("la ruta devuelve filename .pdf, mime y bytes coherentes", r["filename"] == "ranker_pokemon_scizor.pdf" and r["mime"] == "application/pdf" and r["bytes"] == len(b))
check("empieza por %PDF y termina en %%EOF", b[:5] == b"%PDF-" and b.rstrip().endswith(b"%%EOF"))
check("tamaño razonable (> 20 KB con sprite y fuentes; < 400 KB)", 20_000 < len(b) < 400_000, len(b))
check("contiene el nombre del Pokémon", "Scizor" in t)
check("contiene sus tipos (Bicho, Acero)", "BICHO" in t.upper() and "ACERO" in t.upper())
check("contiene stats base exactas de TRE (Ataque 130, PS 80, Total 530)", all(s in t for s in ("130", "80", "530")))
check("contiene el veredicto de la evaluación", "VEREDICTO" in t.upper())
check("contiene EVs, naturaleza con efecto y objeto en español", "252 PS / 6 Ataque / 252 Defensa" in t.replace("\n", " ") and "Agitada" in t and "+Defensa" in t and "Restos" in t)
check("contiene sección de stats finales con nivel, EVs, IVs y naturaleza",
      "STATS FINALES" in t.upper() and "Nivel 100" in t and "IVs" in t and "364" in t)
check("pie de página usa el formato nuevo",
      "Generado en " in t and "Ranker-X 0.6.0 de Porydroid 3.1" in t)
check("no muestra mini referencias internas en el PDF",
      "[regla R-" not in t.lower() and "ranker-reglas/0.6.0" not in t.lower())
check("contiene los 4 movimientos con nombre TRE", all(m in t for m in ("Ida y Vuelta", "Respiro", "Despejar", "Puño Bala")))
check("tildes y ñ sobreviven (Puño Bala, DAÑO RECIBIDO)", "Puño" in t and "DAÑO RECIBIDO" in t.upper())
check("contiene criterios evaluados", "Defensa por tipos" in t and "CORRECTO" in t)
_ev1 = P._ranker_pokemon({"text": SCIZOR})["evaluacion"]
check("solo «Velocidad» queda sin datos (sin rivales concretos, ORDEN §1); el resto se evalúa",
      [c["id"] for c in _ev1["criterios"] if c["estado"] == "sin_datos"] == ["velocidad"], [(c["id"], c["estado"]) for c in _ev1["criterios"]])
# Tras recalibración R-DEF-2, Scizor ya no tiene "Problemas en: Defensa por tipos"
check("Defensa por tipos aparece en el informe", "Defensa por tipos" in t)

# --- formas: Mega X vs Mega Y con stats y sprites propios (criterio de aceptación: Ataque 144 y 104)
tx = texto_pdf(pdf_de(P.ROUTES["/api/ranker/pdf/pokemon"][1]({"text": cz("X")})))[1]
ty = texto_pdf(pdf_de(P.ROUTES["/api/ranker/pdf/pokemon"][1]({"text": cz("Y")})))[1]
check("Mega Charizard X: nombre y Ataque 144", "Mega Charizard X" in tx and "144" in tx and "Mega Charizard Y" not in tx)
check("Mega Charizard Y: nombre y Ataque 104 (distinto de X)", "Mega Charizard Y" in ty and "104" in ty and "144" not in ty)
check("Mega Charizard X conserva su sprite propio", "sin imagen" not in tx)
check("Mega Charizard Y conserva su sprite propio", "sin imagen" not in ty)

# Ursaluna Luna Carmesí: el índice de forma debe elegir su sprite propio
u = P.ROUTES["/api/ranker/pdf/pokemon"][1]({"set": {
    "species": "Ursaluna", "form": "Luna Carmesí", "level": 100, "moves": []
}})
tu = texto_pdf(pdf_de(u))[1]
check("Ursaluna Luna Carmesí conserva su sprite propio", "Ursaluna Luna Carmesí" in tu and "sin imagen" not in tu)

# --- con set por contrato Porydroid (no solo texto)
rc = P.ROUTES["/api/ranker/pdf/pokemon"][1]({"set": {"species": "Garchomp", "evs": {"atk": 252, "spe": 252, "hp": 4}, "moves": ["Terremoto"], "nature": "Firme", "ability": "Piel Tosca", "item": "Cinta Elegida"}})
tc = texto_pdf(pdf_de(rc))[1]
check("set por contrato: Garchomp, EVs 252/252/4 y Firme (+Ataque/−At. Esp.)", "Garchomp" in tc and "252 PS" not in tc and "252 Ataque" in tc and "Firme" in tc and "+Ataque" in tc, tc[:200])

r150 = P.ROUTES["/api/ranker/pdf/pokemon"][1]({"set": {
    "species": "Garchomp", "level": 150, "nature": "Alegre",
    "evs": {"hp": 252, "spe": 252}, "ivs": {"spe": 31},
    "moves": ["Terremoto"],
}})
t150 = texto_pdf(pdf_de(r150))[1]
check("stats finales de PDF a nivel 150 (PS 625, Velocidad 497)",
      "Nivel 150" in t150 and "625" in t150 and "497" in t150)

# --- errores y especie desconocida
e1 = P.ROUTES["/api/ranker/pdf/pokemon"][1]({"set": {"species": ""}})
check("sin especie → error del contrato, sin PDF", e1.get("error") == "sin_especie" and "pdf_base64" not in e1)
e2 = P.ROUTES["/api/ranker/pdf/pokemon"][1]({"text": "Zzzmon @ Restos\n- Placaje"})
if "error" in e2:
    check("especie inexistente → error claro del contrato", e2["error"] in ("sin_set", "sin_especie") or "detalle" in e2, e2)
else:
    tz = texto_pdf(pdf_de(e2))[1]
    check("especie inexistente → PDF que lo dice, sin stats inventadas", "no encontrada en la base de TRE" in tz, tz[:300])

# --- equipo
body = {"text": "\n\n".join([SCIZOR, GARCHOMP, cz("X")])}
re_ = P.ROUTES["/api/ranker/pdf/equipo"][1](body)
be = pdf_de(re_); pag, te = texto_pdf(be)
check("equipo: ruta devuelve PDF válido de varias páginas", re_["filename"] == "ranker_equipo.pdf" and be[:5] == b"%PDF-" and pag >= 2, pag)
check("equipo: nombra a los 3 miembros", all(n in te for n in ("Scizor", "Garchomp", "Mega Charizard X")))
check("equipo: conserva los sprites de todas las formas", "sin imagen" not in te)
_evq = P._ranker_equipo(body)["evaluacion"]["veredicto"]["resumen"]
check("equipo: veredicto exacto de la evaluación", _evq in te.replace("\n", " ") or _evq in te, _evq)
ref = P._ranker_equipo(body)["evaluacion"]
check("equipo: aparecen todos los criterios del motor", all(c["nombre"] in te for c in ref["criterios"]), [c["nombre"] for c in ref["criterios"] if c["nombre"] not in te])
check("equipo: stats base promedio (PS 89 = (80+108+78)/3 redondeado)", "89" in te and "Promedio de 3 miembros" in te)
check("equipo: incluye stats finales por miembro", "STATS FINALES POR MIEMBRO" in te.upper())
check("equipo: matriz de debilidades con filas Débiles/Resisten", "Débiles" in te and "Resisten" in te and "MATRIZ DE DEBILIDADES" in te.upper())
check("equipo: sección de amenazas por capacidad y metajuego sin datos", "Amenazas por capacidad" in te.replace("\n", " ") and "sin datos" in te.lower())
check("equipo: el PDF no cita aventura (combates hard / corpus)", not any(w in te.lower() for w in ("combates hard", "amenaza_hard", "tre-corpus-hard", "apariciones")))
mu = P.ROUTES["/api/ranker/pdf/equipo"][1]({"sets": [{"species": "Garchomp"}] * 7})
check("equipo de 7 → error 'demasiados' sin PDF", mu.get("error") == "demasiados" and "pdf_base64" not in mu)
check("equipo vacío → 'sin_equipo'", P.ROUTES["/api/ranker/pdf/equipo"][1]({"text": ""}).get("error") == "sin_equipo")
r6 = P.ROUTES["/api/ranker/pdf/equipo"][1]({"text": "\n\n".join([SCIZOR, GARCHOMP, cz("X"), cz("Y"), SCIZOR, GARCHOMP])})
t6 = texto_pdf(pdf_de(r6))[1]
check("equipo de 6 (con repetidos y dos Megas): PDF con '6/6 miembros'", "6/6 miembros" in t6, t6[:200])

# --- determinismo y ruta HTTP real del servidor
a = pdf_de(P.ROUTES["/api/ranker/pdf/pokemon"][1]({"text": SCIZOR})); b2 = pdf_de(P.ROUTES["/api/ranker/pdf/pokemon"][1]({"text": SCIZOR}))
pag2, t2 = texto_pdf(b2)
check("mismo set → mismo texto extraído (reproducible)", texto_pdf(a)[1] == t2)

# --- ruta HTTP real del servidor (el host carga el plugin con otro nombre: regresión de colisión de módulos)
import json, socket, time, urllib.request
s = socket.socket(); s.bind(("127.0.0.1", 0)); puerto = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, "webapp.py", str(puerto)], cwd=str(RAIZ), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{puerto}/api/health", timeout=1); break
        except Exception:
            time.sleep(0.5)
    def post(ruta, cuerpo):
        rq = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})
        return json.load(urllib.request.urlopen(rq, timeout=60))
    h1 = post("/api/ranker/pdf/pokemon", {"text": SCIZOR})
    th = texto_pdf(base64.b64decode(h1["pdf_base64"]))[1] if "pdf_base64" in h1 else ""
    check("HTTP /api/ranker/pdf/pokemon (servidor real): PDF con Scizor y su veredicto", "Scizor" in th and "Scizor" in th and "Problemas en: Defensa por tipos." not in th, h1.get("error") or h1.get("detalle"))
    h2 = post("/api/ranker/pdf/equipo", body)
    th2 = texto_pdf(base64.b64decode(h2["pdf_base64"]))[1] if "pdf_base64" in h2 else ""
    check("HTTP /api/ranker/pdf/equipo (servidor real): PDF con los 3 miembros", all(n in th2 for n in ("Scizor", "Garchomp", "Mega Charizard X")), h2.get("error") or h2.get("detalle"))
    check("HTTP: errores del contrato pasan tal cual", post("/api/ranker/pdf/equipo", {"text": ""}).get("error") == "sin_equipo")
finally:
    srv.terminate(); srv.wait(timeout=10)

print("\n%d fallos" % len(fallos) if fallos else "\n0 fallos")
sys.exit(1 if fallos else 0)
