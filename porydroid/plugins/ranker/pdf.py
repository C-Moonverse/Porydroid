"""Ranker-X: informes PDF (ficha por Pokémon e informe de equipo).

Reemplaza el uso de `core/pdf_report.py` para Ranker (ese módulo espera las claves del Ranker antiguo —grade, score,
pokemon…— y por eso salía vacío). Este módulo consume el contrato NUEVO (`evaluacion` + `explicacion`) y solo muestra
datos que existen: base de TRE (`core.tre_store`), la evaluación de Ranker-X y las referencias de cada afirmación.
No inventa nada: sin IVs no calcula stats finales; sin fuente de usos/tiers no muestra usos ni tiers.

API:
    pdf_pokemon(body) -> dict   # mismo body que /api/ranker/pokemon ({set}|{text})
    pdf_equipo(body)  -> dict   # mismo body que /api/ranker/equipo  ({sets}|{text})
  Devuelven {"filename","mime","bytes","pdf_base64"} o el dict de error de la evaluación ({"error", "detalle"}).
    construir_pokemon(set_, evaluacion, explicacion, avisos=()) -> bytes
    construir_equipo(sets, evaluacion, explicacion, avisos=()) -> bytes
"""
from __future__ import annotations

import base64
import datetime
import io
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent.parent                       # porydroid/
for _p in (str(_HERE), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

PW, PH = A4
M = 28.0                                           # margen
CW = PW - 2 * M                                    # ancho útil

# ---- paleta (la de las capturas de referencia: rojo, gris oscuro, amarillo) -------------------------------------
ROJO, OSCURO, AMARILLO = "#D9444F", "#2B2B2B", "#FFBE00"
GRIS, GRIS_CLARO, BLANCO = "#8A8F98", "#EDEDED", "#FFFFFF"
ESTADO_COLOR = {"ok": "#2E9E5B", "atencion": "#E0A100", "problema": "#C62828", "sin_datos": "#8A8F98"}
ESTADO_TXT = {"ok": "CORRECTO", "atencion": "A REVISAR", "problema": "PROBLEMA", "sin_datos": "SIN DATOS"}
TIPO_COLOR = {
    "Normal": "#A8A77A", "Fire": "#EE8130", "Water": "#6390F0", "Electric": "#F7D02C", "Grass": "#7AC74C",
    "Ice": "#96D9D6", "Fighting": "#C22E28", "Poison": "#A33EA1", "Ground": "#E2BF65", "Flying": "#A98FF3",
    "Psychic": "#F95587", "Bug": "#A6B91A", "Rock": "#B6A136", "Ghost": "#735797", "Dragon": "#6F35FC",
    "Dark": "#705746", "Steel": "#B7B7CE", "Fairy": "#D685AD",
}
TIPOS = list(TIPO_COLOR)
TIPO_ES = {"Normal": "Normal", "Fire": "Fuego", "Water": "Agua", "Electric": "Eléctrico", "Grass": "Planta", "Ice": "Hielo",
           "Fighting": "Lucha", "Poison": "Veneno", "Ground": "Tierra", "Flying": "Volador", "Psychic": "Psíquico",
           "Bug": "Bicho", "Rock": "Roca", "Ghost": "Fantasma", "Dragon": "Dragón", "Dark": "Siniestro", "Steel": "Acero",
           "Fairy": "Hada"}
STAT_ES = [("hp", "PS"), ("atk", "Ataque"), ("def", "Defensa"), ("spa", "At. Esp."), ("spd", "Def. Esp."), ("spe", "Velocidad")]
STAT_NOMBRE = dict(STAT_ES)
CAT_ES = {"physical": "Físico", "special": "Especial", "status": "Estado"}
ROL_COLOR_NIVEL = {"ok": "#2E9E5B", "atencion": "#E0A100", "problema": "#C62828", "sin_datos": "#8A8F98"}

_FUENTES_OK = False


def _fuentes():
    """Registra DejaVu Sans (incluida en plugins/ranker/fuentes/) para tener tildes, ñ, ¿ y símbolos."""
    global _FUENTES_OK
    if _FUENTES_OK:
        return
    pdfmetrics.registerFont(TTFont("DV", str(_HERE / "fuentes" / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DV-B", str(_HERE / "fuentes" / "DejaVuSans-Bold.ttf")))
    _FUENTES_OK = True


def _fold(s: Any) -> str:
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return re.sub(r"[^a-z0-9]+", "", "".join(c for c in s if not unicodedata.combining(c)))


def _sprite_key(s: Any) -> str:
    s = str(s or "").replace("♀", "__female__").replace("♂", "__male__").lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("__female__", "♀").replace("__male__", "♂")
    return re.sub(r"[^a-z0-9♀♂]+", "", s)


def _tipo_en(t: Any) -> Optional[str]:
    from core.type_chart import normalize_type
    return normalize_type(t)


def _plural(n: int, uno: str, otros: str) -> str:
    return f"{n} {uno if n == 1 else otros}"


# ---- datos de TRE (solo lectura) --------------------------------------------------------------------------------
def _ficha(species: str, form: str = "") -> Optional[Dict[str, Any]]:
    """Ficha TRE de la especie/forma: nombre, tipos (inglés), stats base, habilidades. None si no existe."""
    from core import tre_store as S
    for nombre in ([f"{form} {species}".strip(), f"{species} {form}".strip()] if form else [species]):
        c = S.form_card(nombre)
        if c:
            return {"nombre": c.get("form_name") or c.get("species") or species, "especie": c.get("species"),
                    "form_index": c.get("form_index"),
                    "tipos": [t for t in (_tipo_en(x) for x in (c.get("types") or [])) if t],
                    "base": c.get("base_stats") or {}, "habilidades": c.get("abilities") or [], "fuente_stats": c.get("stats_source")}
    return None


_SPRITES = None


def _sprite_pack():
    global _SPRITES
    if _SPRITES is None:
        import json
        ruta = _ROOT / "data" / "sprite_pack.json"
        _SPRITES = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    return _SPRITES


def _sprite_png(species: str, form: str = "", form_index: Optional[int] = None) -> Optional[bytes]:
    """Render frontal 64x64 de la especie/forma exacta (ampliado x4 sin suavizar). None si el pack no la tiene."""
    pack = _sprite_pack()
    formas = (pack.get("f") or {}).get(_sprite_key(species)) or []
    if not formas:
        return None
    if form_index is not None:
        hit = next((f for f in formas if f.get("i") == form_index), None)
    else:
        objetivo = {_fold(species)} if not form else {
            _fold(form), _fold(f"{form} {species}"), _fold(f"{species} {form}")
        }
        hit = next((f for f in formas if _fold(f.get("name")) in objetivo), None)
        if hit is None and not form:
            hit = next((f for f in formas if f.get("base")), None)
    if hit is None:
        return None                                  # forma sin sprite propio: no se sustituye por otra forma
    ruta = _ROOT / "web" / "assets" / "renders_front" / f"{hit.get('sprite')}.png"
    if not ruta.exists():
        return None
    try:
        from PIL import Image
        im = Image.open(ruta).convert("RGBA")
        im = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
        b = io.BytesIO()
        im.save(b, "PNG")
        return b.getvalue()
    except Exception:
        return ruta.read_bytes()


def _mult(atk: str, tipos: Sequence[str]) -> float:
    from core.type_chart import effectiveness
    t = list(tipos) + [None, None]
    return float(effectiveness(atk, t[0], t[1]))


# ---- lienzo con paginación --------------------------------------------------------------------------------------
class Doc:
    def __init__(self, titulo: str, subtitulo: str, regla_ver: str):
        _fuentes()
        self.buf = io.BytesIO()
        self.c = canvas.Canvas(self.buf, pagesize=A4)
        self.c.setTitle(titulo)
        self.c.setAuthor("Ranker-X (Porydroid)")
        self.c.setSubject(subtitulo)
        self.titulo, self.regla_ver, self.pag = titulo, regla_ver, 0
        self.hoy = datetime.date.today().isoformat()
        self.y = 0.0
        self._nueva()

    # -- páginas
    def _nueva(self):
        if self.pag:
            self._pie()
            self.c.showPage()
        self.pag += 1
        c = self.c
        c.setFillColor(OSCURO); c.rect(0, PH - 30, PW, 30, stroke=0, fill=1)
        c.setFillColor(ROJO); c.rect(0, PH - 30, 150, 30, stroke=0, fill=1)
        c.setFillColor(BLANCO); c.setFont("DV-B", 12); c.drawString(M, PH - 20, "RANKER-X")
        c.setFont("DV", 8.5); c.drawRightString(PW - M, PH - 19.5, self.titulo)
        self.y = PH - 30 - 16

    def _pie(self):
        c = self.c
        c.setStrokeColor(GRIS_CLARO); c.setLineWidth(0.6); c.line(M, 30, PW - M, 30)
        c.setFillColor(GRIS); c.setFont("DV", 6.8)
        c.drawString(M, 20, f"Generado en {self.hoy}, Ranker-X 0.6.0 de Porydroid 3.1")
        c.drawRightString(PW - M, 20, f"Pág. {self.pag}")

    def espacio(self, h: float):
        if self.y - h < 40:
            self._nueva()

    def cerrar(self) -> bytes:
        self._pie()
        self.c.save()
        return self.buf.getvalue()

    # -- primitivas
    def texto(self, x, y, s, fuente="DV", tam=8.5, color=OSCURO, derecha=False, centro=False):
        c = self.c
        c.setFillColor(color); c.setFont(fuente, tam)
        (c.drawRightString if derecha else c.drawCentredString if centro else c.drawString)(x, y, s)

    def parrafo(self, x, s, ancho, fuente="DV", tam=8.5, color=OSCURO, interlinea=1.28, salto=True) -> float:
        """Dibuja texto ajustado desde self.y hacia abajo (con salto de página). Devuelve el alto usado."""
        lineas = simpleSplit(str(s), fuente, tam, ancho)
        h = 0.0
        for ln in lineas:
            if salto:
                self.espacio(tam * interlinea)
            self.y -= tam * interlinea
            self.texto(x, self.y + tam * 0.22, ln, fuente, tam, color)
            h += tam * interlinea
        return h

    def titulo_seccion(self, s: str):
        self.espacio(40)
        self.y -= 6
        c = self.c
        c.setFillColor(ROJO); c.rect(M, self.y - 14, 4, 14, stroke=0, fill=1)
        self.texto(M + 10, self.y - 11, s.upper(), "DV-B", 10, OSCURO)
        self.y -= 22

    def chip(self, x, y, s, fondo, color=BLANCO, tam=7, pad=5, alto=11) -> float:
        """Etiqueta redondeada con su esquina inferior izquierda en (x, y). Devuelve su ancho."""
        w = pdfmetrics.stringWidth(s, "DV-B", tam) + 2 * pad
        self.c.setFillColor(fondo); self.c.roundRect(x, y, w, alto, 3, stroke=0, fill=1)
        self.texto(x + pad, y + (alto - tam) / 2 + 1, s, "DV-B", tam, color)
        return w

    def chips_tipos(self, x, y, tipos: Sequence[str], tam=7.5) -> float:
        for t in tipos:
            x += self.chip(x, y, TIPO_ES.get(t, t).upper(), TIPO_COLOR.get(t, GRIS), tam=tam, alto=12) + 4
        return x

    def barra(self, x, y, w, h, valor, maximo, color, fondo="#E3E3E3"):
        self.c.setFillColor(fondo); self.c.rect(x, y, w, h, stroke=0, fill=1)
        if valor and maximo:
            self.c.setFillColor(color); self.c.rect(x, y, max(0.0, min(1.0, valor / maximo)) * w, h, stroke=0, fill=1)

    def imagen(self, png: Optional[bytes], x, y, w, h):
        c = self.c
        if png:
            c.drawImage(ImageReader(io.BytesIO(png)), x, y, w, h, mask="auto", preserveAspectRatio=True, anchor="c")
        else:
            c.setStrokeColor(GRIS_CLARO); c.setFillColor("#F6F6F6"); c.roundRect(x, y, w, h, 4, stroke=1, fill=1)
            self.texto(x + w / 2, y + h / 2 - 3, "sin imagen", "DV", 7, GRIS, centro=True)

    def caja(self, x, y, w, h, fondo=BLANCO, borde=GRIS_CLARO, radio=5):
        self.c.setFillColor(fondo); self.c.setStrokeColor(borde); self.c.setLineWidth(0.8)
        self.c.roundRect(x, y, w, h, radio, stroke=1, fill=1)


# ---- bloques reutilizables --------------------------------------------------------------------------------------
def _barras_stats(d: Doc, x, y_top, ancho, base: Dict[str, Any], nat: Optional[Dict[str, Any]] = None,
                  titulo="Stats base (TRE)", maximo=200):
    """Seis barras de stats base. Devuelve el alto usado. `nat` = {'plus','minus'} marca la naturaleza."""
    d.texto(x, y_top - 8, titulo, "DV-B", 8, GRIS)
    y, tot = y_top - 12, 0
    for k, nom in STAT_ES:
        v = int(base.get(k) or 0)
        tot += v
        col = ROJO if v >= 100 else AMARILLO if v >= 70 else GRIS
        marca = "+" if nat and nat.get("plus") == k else "−" if nat and nat.get("minus") == k else ""
        d.texto(x, y - 9, nom + (f" {marca}" if marca else ""), "DV-B" if marca else "DV", 7.5, OSCURO)
        d.barra(x + 52, y - 9.5, ancho - 52 - 30, 9, v, maximo, col)
        d.texto(x + ancho, y - 8.2, str(v), "DV-B", 7.5, OSCURO, derecha=True)
        y -= 13
    d.texto(x, y - 9, "Total", "DV-B", 7.5, GRIS)
    d.texto(x + ancho, y - 9, str(tot), "DV-B", 8, OSCURO, derecha=True)
    return (y_top - y) + 12


def _celda_mult(d: Doc, x, y, w, h, m: float, tam=7):
    if m == 0:
        fondo, fg = "#444B55", BLANCO
    elif m >= 4:
        fondo, fg = "#C62828", BLANCO
    elif m >= 2:
        fondo, fg = "#F28B82", OSCURO
    elif m <= 0.25:
        fondo, fg = "#2E9E5B", BLANCO
    elif m < 1:
        fondo, fg = "#A8DDB5", OSCURO
    else:
        fondo, fg = "#F6F6F6", GRIS
    d.c.setFillColor(fondo); d.c.rect(x, y, w, h, stroke=0, fill=1)
    s = "0" if m == 0 else "¼" if m == 0.25 else "½" if m == 0.5 else ("" if m == 1 else f"{m:g}")
    d.texto(x + w / 2, y + h / 2 - tam * 0.35, s, "DV-B", tam, fg, centro=True)


def _cabecera_tipos(d: Doc, x0, y, cw, ancho_nombre):
    for i, t in enumerate(TIPOS):
        cx = x0 + ancho_nombre + i * cw
        d.c.setFillColor(TIPO_COLOR[t]); d.c.rect(cx, y, cw, 12, stroke=0, fill=1)
        d.texto(cx + cw / 2, y + 3.6, TIPO_ES[t][:3].upper(), "DV-B", 5.6, BLANCO, centro=True)


def _matriz_cobertura(d: Doc, cubiertos: Sequence[str], no_cubiertos: Sequence[str]):
    cub = {_tipo_en(t) for t in cubiertos}
    cw = CW / 18
    d.espacio(34)
    y = d.y - 12
    for i, t in enumerate(TIPOS):
        cx = M + i * cw
        d.c.setFillColor(TIPO_COLOR[t]); d.c.rect(cx, y, cw, 12, stroke=0, fill=1)
        d.texto(cx + cw / 2, y + 3.6, TIPO_ES[t][:3].upper(), "DV-B", 5.6, BLANCO, centro=True)
        ok = t in cub
        d.c.setFillColor("#2E9E5B" if ok else "#E3E3E3"); d.c.rect(cx, y - 14, cw, 14, stroke=0, fill=1)
        d.texto(cx + cw / 2, y - 10, "✓" if ok else "—", "DV-B", 8, BLANCO if ok else GRIS, centro=True)
    d.y = y - 20


def _resumir(just: str, cr: Dict[str, Any]) -> str:
    """Justificaciones largas (p. ej. una frase por amenaza) se resumen en la tabla; el texto completo va en «Detalle y fuentes»."""
    if cr.get("id") == "amenazas_capacidad":
        sin = (cr.get("datos") or {}).get("sin_respuesta") or []
        return ("Arquetipos de amenaza por capacidad; " + (f"sin respuesta: {', '.join(k.replace('_', ' ') for k in sin)}." if sin else "todos con respuesta.")
                + " Detalle más abajo.")
    if len(just) > 240:
        corte = just[:240].rsplit(". ", 1)[0] if ". " in just[:240] else just[:240].rsplit(" ", 1)[0]
        return corte.rstrip(".;, ") + "… (completo en «Detalle y fuentes»)"
    return just


def _tabla_criterios(d: Doc, criterios: List[Dict[str, Any]]):
    """Una fila por criterio: nombre, estado, nota con barra y justificación (una sola vez, sin repetir título)."""
    xn, xe, xp, xj = M + 4, M + 138, M + 196, M + 286
    wj = PW - M - xj - 4
    for cr in criterios:
        est = cr.get("estado") or "sin_datos"
        just = _resumir((cr.get("justificacion") or "").strip(), cr)
        lineas = simpleSplit(just, "DV", 7.6, wj) or [""]
        h = max(26.0, 9 + 9.7 * len(lineas))
        d.espacio(h + 4)
        top = d.y
        d.caja(M, top - h, CW, h, BLANCO, GRIS_CLARO, 3)
        d.c.setFillColor(ESTADO_COLOR.get(est, GRIS)); d.c.rect(M, top - h, 4, h, stroke=0, fill=1)
        nom = cr.get("nombre") or cr.get("id", "")
        tam_n = 8.2
        while pdfmetrics.stringWidth(nom, "DV-B", tam_n) > xe - xn - 6 and tam_n > 6.2:
            tam_n -= 0.3
        d.texto(xn + 2, top - 12, nom, "DV-B", tam_n, OSCURO)
        d.chip(xe, top - 16, ESTADO_TXT.get(est, est.upper()), ESTADO_COLOR.get(est, GRIS), tam=6.2, alto=10.5)
        pt = cr.get("puntuacion")
        if pt is not None:
            d.barra(xp, top - 14, 46, 6, pt, 10, ESTADO_COLOR.get(est, GRIS))
            d.texto(xp + 50, top - 14.5, f"{pt}/10", "DV-B", 7, OSCURO)
        else:
            d.texto(xp, top - 14.5, "sin nota", "DV", 7, GRIS)
        yy = top - 11
        for ln in lineas:
            d.texto(xj, yy, ln, "DV", 7.6, "#333333")
            yy -= 9.7
        d.y = top - h - 4


def _veredicto(d: Doc, ver: Dict[str, Any], extra_miembros: Optional[List[str]] = None):
    nivel = ver.get("nivel") or "sin_datos"
    col = ROL_COLOR_NIVEL.get(nivel, GRIS)
    resumen = (ver.get("resumen") or "").strip()
    lineas = simpleSplit(resumen, "DV", 8.6, CW - 130)
    h = max(40.0, 22 + 11 * len(lineas) + (11 if extra_miembros else 0))
    d.espacio(h + 6)
    top = d.y
    d.caja(M, top - h, CW, h, "#FAFAFA", col, 5)
    d.c.setFillColor(col); d.c.roundRect(M, top - h, 110, h, 5, stroke=0, fill=1)
    d.texto(M + 55, top - h / 2 + 4, "VEREDICTO", "DV-B", 7.5, BLANCO, centro=True)
    d.texto(M + 55, top - h / 2 - 8, {"ok": "CORRECTO", "atencion": "A REVISAR", "problema": "CON PROBLEMAS"}.get(nivel, "SIN DATOS"),
            "DV-B", 9, BLANCO, centro=True)
    yy = top - 14
    for ln in lineas:
        d.texto(M + 120, yy, ln, "DV", 8.6, OSCURO)
        yy -= 11
    if extra_miembros:
        d.texto(M + 120, yy, "Miembros con problemas: " + ", ".join(extra_miembros), "DV-B", 7.6, "#C62828")
    d.y = top - h - 8


def _notas_no_evaluado(d: Doc, pendientes: Sequence[str]):
    if not pendientes:
        return
    d.titulo_seccion("Qué no evalúa este informe")
    for p in pendientes:
        d.parrafo(M + 8, "• " + p, CW - 12, "DV", 7.8, "#444444")
    d.y -= 4


def _fuentes_detalle(d: Doc, criterios: List[Dict[str, Any]], explicacion: Dict[str, Any]):
    """Afirmaciones con su referencia. Sin título ni veredicto repetidos: el cuerpo ya los muestra."""
    d.titulo_seccion("Detalle y fuentes")
    visto = set()
    for cr in criterios:
        filas = []
        for a in cr.get("afirmaciones") or []:
            t = (a.get("texto") or "").strip()
            if not t or t in visto or t == (cr.get("justificacion") or "").strip():
                continue
            visto.add(t)
            filas.append(a)
        if not filas:
            continue
        d.espacio(24)
        d.texto(M, d.y - 9, cr.get("nombre") or cr.get("id"), "DV-B", 8, ROJO)
        d.y -= 12
        for a in filas:
            d.parrafo(M + 8, "• " + a["texto"], CW - 12, "DV", 7.6, OSCURO)
        d.y -= 3
    d.y -= 2


def _recomendaciones(d: Doc, explicacion: Dict[str, Any]):
    recs = [ln for ln in (explicacion.get("lineas") or []) if ln.get("seccion") == "recomendaciones"]
    if not recs:
        return
    d.titulo_seccion("Qué mejorar")
    for ln in recs:
        d.parrafo(M + 8, ln.get("texto", ""), CW - 12, "DV", 8.2, OSCURO)
        d.y -= 2


def _regla_ver(explicacion: Dict[str, Any], evaluacion: Dict[str, Any]) -> str:
    for ln in explicacion.get("lineas") or []:
        r = ln.get("ref") or {}
        if r.get("tipo") == "regla" and r.get("fuente"):
            return r["fuente"]
    return str(evaluacion.get("esquema") or "reglas Ranker-X")


def _nombre_set(s: Dict[str, Any], ficha: Optional[Dict[str, Any]]) -> str:
    return (ficha or {}).get("nombre") or " ".join(x for x in (s.get("form"), s.get("species")) if x) or "?"


def _sprite_lookup(s: Dict[str, Any], ficha: Optional[Dict[str, Any]]) -> tuple[str, str, Optional[int]]:
    """Resuelve la especie base y el índice TRE usados por el pack de sprites."""
    species = (ficha or {}).get("especie") or s.get("species", "")
    form = s.get("form", "") if ficha and ficha.get("nombre") != ficha.get("especie") else ""
    form_index = ficha.get("form_index") if ficha and ficha.get("form_index") is not None else s.get("form_index")
    return species, form, form_index


def _naturaleza(nombre: str) -> Optional[Dict[str, Any]]:
    if not nombre:
        return None
    try:
        from core import set_contract as SC
        return SC._nature_by_name(nombre)
    except Exception:
        return None


def _texto_naturaleza(nombre: str, nat: Optional[Dict[str, Any]]) -> str:
    if not nombre:
        return "no indicada"
    if not nat or nat.get("is_neutral") or not nat.get("plus"):
        return f"{nombre} (neutra)" if nat else nombre
    return f"{nombre} (+{STAT_NOMBRE.get(nat['plus'], nat['plus'])} / −{STAT_NOMBRE.get(nat['minus'], nat['minus'])})"


def _texto_evs(evs: Dict[str, Any]) -> str:
    partes = [f"{int(v)} {STAT_NOMBRE[k]}" for k, _ in STAT_ES for v in [evs.get(k) or 0] if int(v)]
    tot = sum(int(v or 0) for v in evs.values())
    return (" / ".join(partes) if partes else "sin EVs indicados") + (f"   (total {tot}/510)" if partes else "")


def _texto_ivs(ivs: Dict[str, Any]) -> str:
    return " / ".join(f"{int(ivs.get(k, 31))} {nom}" for k, nom in STAT_ES)


def _stats_finales(set_: Dict[str, Any], ficha: Optional[Dict[str, Any]]) -> Optional[Dict[str, int]]:
    if not ficha:
        return None
    from motor.motor_e2 import calcular_stats_finales
    return calcular_stats_finales(
        ficha.get("base") or {},
        level=set_.get("level") or 100,
        evs=set_.get("evs") or {},
        ivs=set_.get("ivs") or {},
        nature=set_.get("nature") or None,
    )


def _seccion_stats_finales(d: Doc, set_: Dict[str, Any], ficha: Optional[Dict[str, Any]]) -> None:
    final = _stats_finales(set_, ficha)
    if not final:
        return
    d.titulo_seccion("Stats finales")
    nivel = max(1, min(int(set_.get("level") or 100), 150))
    nat = _naturaleza(set_.get("nature", ""))
    detalle = (
        f"Nivel {nivel} · Naturaleza: {_texto_naturaleza(set_.get('nature', ''), nat)} · "
        f"EVs: {_texto_evs(set_.get('evs') or {})} · "
        f"IVs: {_texto_ivs(set_.get('ivs') or {})}"
    )
    d.parrafo(M + 8, detalle, CW - 12, "DV", 7.2, GRIS)
    d.espacio(104)
    top = d.y
    d.caja(M, top - 96, CW, 96, BLANCO, GRIS_CLARO, 5)
    h = _barras_stats(d, M + 8, top - 4, CW - 16, final, nat,
                      f"Stats finales · nivel {nivel}", maximo=600)
    d.y = top - max(96, h + 8) - 8


# ====================================================================================================================
# FICHA INDIVIDUAL
# ====================================================================================================================
def construir_pokemon(set_: Dict[str, Any], evaluacion: Dict[str, Any], explicacion: Dict[str, Any], avisos: Sequence[str] = ()) -> bytes:
    from datos_tre import DatosTRE
    ficha = _ficha(set_.get("species", ""), set_.get("form", ""))
    nombre = _nombre_set(set_, ficha)
    d = Doc(f"Informe de Pokémon · {nombre}", f"Evaluación de {nombre}", _regla_ver(explicacion, evaluacion))
    c = d.c
    tipos = (ficha or {}).get("tipos") or []
    nat = _naturaleza(set_.get("nature", ""))

    # -- portada: sprite + nombre + tipos + rol
    top = d.y
    alto = 150
    d.caja(M, top - alto, CW, alto, "#FAFAFA", GRIS_CLARO, 6)
    d.imagen(_sprite_png(*_sprite_lookup(set_, ficha)), M + 8, top - alto + 8, 128, 128)
    xt = M + 150
    d.texto(xt, top - 34, nombre, "DV-B", 22, OSCURO)
    d.chips_tipos(xt, top - 56, tipos) if tipos else d.texto(xt, top - 54, "tipos no disponibles en TRE", "DV", 8, GRIS)
    rol = next((cr for cr in evaluacion.get("criterios", []) if cr.get("id") == "rol"), None)
    rol_n = ((rol or {}).get("datos") or {}).get("rol_nombre")
    if rol_n:
        d.texto(xt, top - 76, "Rol", "DV", 7.5, GRIS)
        d.texto(xt + 22, top - 76, rol_n, "DV-B", 9.5, OSCURO)
    if ficha is None:
        d.texto(xt, top - 96, "Especie/forma no encontrada en la base de TRE: sin stats ni tipos.", "DV-B", 8, "#C62828")
    elif ficha.get("fuente_stats"):
        d.texto(xt, top - 96, f"Stats base: fuente «{ficha['fuente_stats']}» (TRE ES 3.1)", "DV", 6.8, GRIS)
    d.y = top - alto - 10

    _veredicto(d, evaluacion.get("veredicto") or {})

    # -- set (izquierda) y stats (derecha)
    top = d.y
    ancho_col = (CW - 14) / 2
    d.espacio(150)
    top = d.y
    d.caja(M, top - 128, ancho_col, 128, BLANCO, GRIS_CLARO, 5)
    d.texto(M + 8, top - 14, "SET", "DV-B", 8, ROJO)
    filas = [("Nivel", str(set_.get("level") or "—")), ("Objeto", set_.get("item") or "no indicado"),
             ("Habilidad", set_.get("ability") or "no indicada"), ("Naturaleza", _texto_naturaleza(set_.get("nature", ""), nat))]
    yy = top - 28
    for k, v in filas:
        d.texto(M + 8, yy, k, "DV", 7.5, GRIS)
        for ln in simpleSplit(v, "DV-B", 8.4, ancho_col - 80)[:2]:
            d.texto(M + 66, yy, ln, "DV-B", 8.4, OSCURO)
            yy -= 10
        yy -= 3
    d.texto(M + 8, yy, "EVs", "DV", 7.5, GRIS)
    for ln in simpleSplit(_texto_evs(set_.get("evs") or {}), "DV-B", 8.0, ancho_col - 80)[:3]:
        d.texto(M + 66, yy, ln, "DV-B", 8.0, OSCURO)
        yy -= 10
    # habilidad: descripción de TRE
    if ficha and set_.get("ability"):
        desc = next((a.get("description") for a in ficha["habilidades"] if _fold(a.get("name")) == _fold(set_["ability"])), "")
        if desc:
            for ln in simpleSplit(desc, "DV", 6.4, ancho_col - 16)[:3]:
                d.texto(M + 8, yy - 2, ln, "DV", 6.4, "#555555")
                yy -= 7.6
    x2 = M + ancho_col + 14
    d.caja(x2, top - 128, ancho_col, 128, BLANCO, GRIS_CLARO, 5)
    if ficha:
        _barras_stats(d, x2 + 8, top - 4, ancho_col - 16, ficha["base"], nat)
    d.y = top - 128 - 10

    _seccion_stats_finales(d, set_, ficha)

    # -- movimientos
    d.titulo_seccion("Movimientos")
    datos = DatosTRE()
    movs = list(set_.get("moves") or [])[:4]
    cw2 = (CW - 8) / 2
    d.espacio(2 * 34 + 6)
    base_y = d.y
    for i in range(4):
        cx, cy = M + (i % 2) * (cw2 + 8), base_y - 32 - (i // 2) * 38
        if i >= len(movs):
            d.caja(cx, cy, cw2, 32, "#F6F6F6", GRIS_CLARO, 4)
            d.texto(cx + 10, cy + 12, "— vacío —", "DV", 8, GRIS)
            continue
        info = datos.move(movs[i]) or {}
        t = _tipo_en(info.get("type"))
        d.caja(cx, cy, cw2, 32, BLANCO, GRIS_CLARO, 4)
        d.c.setFillColor(TIPO_COLOR.get(t, GRIS)); d.c.roundRect(cx, cy, 6, 32, 3, stroke=0, fill=1)
        d.texto(cx + 14, cy + 18, info.get("name") or movs[i], "DV-B", 9.5, OSCURO)
        det = []
        if t:
            det.append(TIPO_ES.get(t, t))
        if info.get("category"):
            det.append(CAT_ES.get(info["category"], info["category"]))
        if info.get("power"):
            det.append(f"pot. {info['power']}")
        d.texto(cx + 14, cy + 6, " · ".join(det) if det else "no encontrado en la base TRE", "DV", 7.2, "#555555" if det else "#C62828")
    d.y = base_y - 2 * 38 - 2

    # -- criterios
    d.titulo_seccion("Criterios de Ranker-X")
    _tabla_criterios(d, evaluacion.get("criterios", []))

    # -- defensa por tipos (matriz real con la tabla estándar usada por el motor)
    if tipos:
        d.titulo_seccion("Daño recibido por tipo")
        cw = CW / 18
        d.espacio(40)
        y = d.y - 12
        _cabecera_tipos(d, M, y, cw, 0)
        for i, t in enumerate(TIPOS):
            _celda_mult(d, M + i * cw, y - 16, cw, 16, _mult(t, tipos))
        d.texto(M, y - 26, "Rojo = débil (×2 / ×4) · verde = resiste (½ / ¼) · gris oscuro = inmune. Sin habilidades ni objetos.",
                "DV", 6.3, GRIS)
        d.y = y - 34

    # -- cobertura ofensiva
    cob = next((cr for cr in evaluacion.get("criterios", []) if cr.get("id") == "cobertura"), None)
    if cob and cob.get("datos"):
        d.titulo_seccion("Cobertura ofensiva (tipos a los que pega súper eficaz)")
        _matriz_cobertura(d, cob["datos"].get("cubiertos", []), cob["datos"].get("no_cubiertos", []))

    _recomendaciones(d, explicacion)
    _fuentes_detalle(d, evaluacion.get("criterios", []), explicacion)
    _notas_no_evaluado(d, (evaluacion.get("veredicto") or {}).get("pendientes") or [])
    if avisos:
        d.titulo_seccion("Avisos al leer el set")
        for a in avisos:
            d.parrafo(M + 8, "• " + str(a), CW - 12, "DV", 7.8, "#444444")
    return d.cerrar()


# ====================================================================================================================
# INFORME DE EQUIPO
# ====================================================================================================================
def construir_equipo(sets: Sequence[Dict[str, Any]], evaluacion: Dict[str, Any], explicacion: Dict[str, Any], avisos: Sequence[str] = ()) -> bytes:
    from datos_tre import DatosTRE
    datos = DatosTRE()
    especies = (evaluacion.get("sujeto") or {}).get("especies") or [s.get("species") for s in sets]
    d = Doc(f"Informe de equipo · {len(sets)} miembros", "Evaluación de equipo", _regla_ver(explicacion, evaluacion))
    fichas = [_ficha(s.get("species", ""), s.get("form", "")) for s in sets]
    miembros = evaluacion.get("miembros") or []
    crit = {cr["id"]: cr for cr in evaluacion.get("criterios", [])}

    # -- portada
    d.texto(M, d.y - 20, "Equipo", "DV-B", 22, OSCURO)
    d.texto(M + 100, d.y - 18, f"{len(sets)}/6 miembros · " + ", ".join(str(e) for e in especies), "DV", 8.4, GRIS)
    d.y -= 30
    _veredicto(d, evaluacion.get("veredicto") or {}, (evaluacion.get("veredicto") or {}).get("miembros_con_problemas"))

    # -- fichas de miembros (2 columnas x 3 filas)
    d.titulo_seccion("Miembros")
    cwm, chm = (CW - 8) / 2, 92
    for i, s in enumerate(sets):
        if i % 2 == 0:
            d.espacio(chm + 6)
            fila_top = d.y
        cx, cy = M + (i % 2) * (cwm + 8), fila_top - chm
        f = fichas[i]
        nivel = (miembros[i].get("nivel") if i < len(miembros) else None) or "sin_datos"
        d.caja(cx, cy, cwm, chm, BLANCO, GRIS_CLARO, 5)
        d.c.setFillColor(ROL_COLOR_NIVEL.get(nivel, GRIS)); d.c.roundRect(cx, cy, 6, chm, 3, stroke=0, fill=1)
        d.imagen(_sprite_png(*_sprite_lookup(s, f)), cx + 10, cy + 12, 68, 68)
        d.texto(cx + 84, cy + chm - 16, _nombre_set(s, f), "DV-B", 11, OSCURO)
        if f and f["tipos"]:
            d.chips_tipos(cx + 84, cy + chm - 32, f["tipos"], tam=6.5)
        nat = _naturaleza(s.get("nature", ""))
        d.texto(cx + 84, cy + chm - 44, f"{s.get('item') or 'sin objeto'} · {s.get('ability') or 'sin habilidad'}", "DV", 7, "#444444")
        d.texto(cx + 84, cy + chm - 54, _texto_naturaleza(s.get("nature", ""), nat)[:48], "DV", 7, "#444444")
        mv = ", ".join((datos.move(m) or {}).get("name") or m for m in (s.get("moves") or [])[:4]) or "sin movimientos"
        yy = cy + chm - 65
        for ln in simpleSplit(mv, "DV", 6.8, cwm - 92)[:2]:
            d.texto(cx + 84, yy, ln, "DV", 6.8, "#444444")
            yy -= 8
        rn = miembros[i].get("rol_nombre") if i < len(miembros) else None
        if rn:
            d.chip(cx + cwm - pdfmetrics.stringWidth(rn.upper(), "DV-B", 6) - 18, cy + 6, rn.upper(), OSCURO, tam=6, alto=10)
        if i % 2 == 1 or i == len(sets) - 1:
            d.y = fila_top - chm - 6

    # -- stats promedio del equipo
    con = [f for f in fichas if f]
    if con:
        prom = {k: sum(int(f["base"].get(k) or 0) for f in con) / len(con) for k, _ in STAT_ES}
        d.titulo_seccion("Stats base promedio del equipo")
        d.espacio(100)
        top = d.y
        _barras_stats(d, M + 4, top, 300, {k: round(v) for k, v in prom.items()}, None, f"Promedio de {len(con)} miembros con ficha TRE (suma de bases)")
        d.y = top - 108

    # -- stats finales por miembro
    finales = [(s, f, _stats_finales(s, f)) for s, f in zip(sets, fichas)]
    if any(v for _, _, v in finales):
        d.titulo_seccion("Stats finales por miembro")
        for s, f, final in finales:
            if not final:
                continue
            d.espacio(38)
            top = d.y
            d.caja(M, top - 34, CW, 34, BLANCO, GRIS_CLARO, 5)
            d.texto(M + 8, top - 15, _nombre_set(s, f), "DV-B", 8, OSCURO)
            vals = " · ".join(f"{nom} {final[k]}" for k, nom in STAT_ES)
            d.texto(M + 8, top - 27, vals, "DV", 6.8, GRIS)
            d.y = top - 40

    # -- matriz de debilidades
    tip_miembros = [(_nombre_set(s, f), f["tipos"]) for s, f in zip(sets, fichas) if f and f["tipos"]]
    if tip_miembros:
        d.titulo_seccion("Matriz de debilidades (daño recibido)")
        anch, cw = 88.0, (CW - 88.0) / 18
        d.espacio(20 + 17 * (len(tip_miembros) + 2))
        y = d.y - 12
        _cabecera_tipos(d, M, y, cw, anch)
        y -= 17
        cuenta_d, cuenta_r = {t: 0 for t in TIPOS}, {t: 0 for t in TIPOS}
        for nom, tp in tip_miembros:
            d.texto(M, y + 4.5, nom[:18], "DV-B", 6.6, OSCURO)
            for i, t in enumerate(TIPOS):
                m = _mult(t, tp)
                cuenta_d[t] += m > 1
                cuenta_r[t] += m < 1
                _celda_mult(d, M + anch + i * cw, y, cw, 16, m)
            y -= 17
        d.texto(M, y + 4.5, "Débiles", "DV-B", 7, "#C62828")
        d.texto(M, y - 12.5, "Resisten", "DV-B", 7, "#2E9E5B")
        for i, t in enumerate(TIPOS):
            nd, nr = cuenta_d[t], cuenta_r[t]
            d.texto(M + anch + i * cw + cw / 2, y + 4.5, str(nd), "DV-B", 8, "#C62828" if nd >= 2 else OSCURO, centro=True)
            d.texto(M + anch + i * cw + cw / 2, y - 12.5, str(nr), "DV-B", 8, "#2E9E5B" if nr else "#C62828", centro=True)
        d.texto(M, y - 26, "Rojo = débil (×2/×4) · verde = resiste · gris oscuro = inmune. No incluye habilidades ni objetos.", "DV", 6.3, GRIS)
        d.y = y - 34

    # -- criterios
    d.titulo_seccion("Criterios de Ranker-X")
    _tabla_criterios(d, evaluacion.get("criterios", []))

    # -- cobertura ofensiva del equipo
    cob = crit.get("cobertura_equipo")
    if cob and cob.get("datos"):
        d.titulo_seccion("Cobertura ofensiva del equipo")
        _matriz_cobertura(d, cob["datos"].get("cubiertos", []), cob["datos"].get("no_cubiertos", []))
    sr = crit.get("sin_resistencia")
    if sr and (sr.get("datos") or {}).get("sin_resistencia"):
        txt = ", ".join(TIPO_ES.get(_tipo_en(t) or t, t) for t in sr["datos"]["sin_resistencia"])
        d.parrafo(M + 4, "Tipos que ningún miembro resiste: " + txt, CW - 8, "DV-B", 8, "#C62828")
        d.y -= 4

    # -- roles
    ro = crit.get("roles")
    if ro and (ro.get("datos") or {}).get("cuenta"):
        d.titulo_seccion("Roles del equipo")
        nombres = ro["datos"].get("nombres") or {}
        xx = M
        d.espacio(20)
        for rid, n in ro["datos"]["cuenta"].items():
            etiqueta = f"{nombres.get(rid, rid)} × {n}"
            if xx + pdfmetrics.stringWidth(etiqueta, "DV-B", 7.5) + 20 > PW - M:
                xx, d.y = M, d.y - 16
            xx += d.chip(xx, d.y - 12, etiqueta, OSCURO, tam=7.5, alto=13) + 5
        d.y -= 22

    # -- amenazas por capacidad (ORDEN §2.3: sin datos de aventura)
    am = crit.get("amenazas_capacidad")
    resp = ((am or {}).get("datos") or {}).get("respuestas") or {}
    if resp:
        import capacidades as _C
        d.titulo_seccion("Amenazas por capacidad")
        d.parrafo(M, "Arquetipos que pueden vencer a un equipo por su función, no por su aparición en el modo aventura. "
                     "La respuesta se calcula con los movimientos, habilidades y objetos del propio equipo. "
                     "Amenazas del metajuego: sin datos (no hay fuente competitiva para TRE).", CW, "DV", 6.9, GRIS)
        d.y -= 2
        xs = [M + 4, M + 250, M + 300]
        d.espacio(16)
        d.c.setFillColor(OSCURO); d.c.rect(M, d.y - 13, CW, 13, stroke=0, fill=1)
        for x, h in zip(xs, ["Arquetipo", "Respuesta", "Miembros"]):
            d.texto(x, d.y - 9.5, h, "DV-B", 7, BLANCO)
        d.y -= 14
        for k, (aid, desc) in enumerate(_C.ARQUETIPOS.items()):
            d.espacio(14)
            if k % 2 == 0:
                d.c.setFillColor("#F4F4F4"); d.c.rect(M, d.y - 13, CW, 13, stroke=0, fill=1)
            quien = resp.get(aid) or []
            d.texto(xs[0], d.y - 9.5, desc.split(" (")[0][:55], "DV", 7.2, OSCURO)
            d.texto(xs[1], d.y - 9.5, "sí" if quien else "NO", "DV-B", 7.6, "#2E9E5B" if quien else "#C62828")
            d.texto(xs[2], d.y - 9.5, ", ".join(quien)[:60], "DV", 7.2, OSCURO)
            d.y -= 13
        d.y -= 6

    # -- problemas por miembro
    ev_m = evaluacion.get("_evaluaciones_miembros") or []
    filas = []
    for i, e in enumerate(ev_m):
        malos = [cr for cr in e.get("criterios", []) if cr.get("estado") in ("problema", "atencion")]
        if malos:
            filas.append((_nombre_set(sets[i], fichas[i]) if i < len(sets) else "?", malos))
    if filas:
        d.titulo_seccion("Qué revisar en cada miembro")
        for nom, malos in filas:
            d.espacio(24)
            d.texto(M, d.y - 9, nom, "DV-B", 8.4, ROJO)
            d.y -= 12
            for cr in malos:
                d.espacio(12)
                d.chip(M + 8, d.y - 10, ESTADO_TXT[cr["estado"]], ESTADO_COLOR[cr["estado"]], tam=5.8, alto=9.5, pad=3.5)
                d.parrafo(M + 70, f"{cr['nombre']}: {cr.get('justificacion', '')}", CW - 74, "DV", 7.4, OSCURO)
            d.y -= 3

    _recomendaciones(d, explicacion)
    _fuentes_detalle(d, evaluacion.get("criterios", []), explicacion)
    _notas_no_evaluado(d, (evaluacion.get("veredicto") or {}).get("pendientes") or [])
    if avisos:
        d.titulo_seccion("Avisos al leer el equipo")
        for a in avisos:
            d.parrafo(M + 8, "• " + str(a), CW - 12, "DV", 7.8, "#444444")
    return d.cerrar()


# ====================================================================================================================
# API (mismo body que las rutas de evaluación)
# ====================================================================================================================
def _envolver(pdf: bytes, nombre: str) -> Dict[str, Any]:
    seguro = re.sub(r"[^A-Za-z0-9_-]+", "_", unicodedata.normalize("NFD", nombre).encode("ascii", "ignore").decode()).strip("_") or "informe"
    return {"filename": f"ranker_{seguro}.pdf", "mime": "application/pdf", "bytes": len(pdf),
            "pdf_base64": base64.b64encode(pdf).decode("ascii")}


def _modulo_plugin():
    """plugin.py de Ranker cargado por ruta: `import plugin` es ambiguo (el host carga cada plugin con un nombre propio
    y otros plugins también tienen `plugin.py`)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("ranker_plugin_para_pdf", _HERE / "plugin.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def pdf_pokemon(body: Dict[str, Any], P=None) -> Dict[str, Any]:
    P = P or _modulo_plugin()
    res = P._ranker_pokemon(body)
    if res.get("error"):
        return res
    if body.get("text"):
        s = P._sets_desde_texto(body["text"])[0][0]
    else:
        s = P._a_ranker(body.get("set") or {})
    pdf = construir_pokemon(s, res["evaluacion"], res["explicacion"], res.get("avisos") or [])
    return _envolver(pdf, "pokemon_" + _fold(s.get("form", "") + s.get("species", "")))


def pdf_equipo(body: Dict[str, Any], P=None) -> Dict[str, Any]:
    P = P or _modulo_plugin()
    res = P._ranker_equipo(body)
    if res.get("error"):
        return res
    sets = P._sets_desde_texto(body["text"])[0] if body.get("text") else [P._a_ranker(c) for c in (body.get("sets") or [])]
    pdf = construir_equipo(sets, res["evaluacion"], res["explicacion"], res.get("avisos") or [])
    return _envolver(pdf, "equipo")
