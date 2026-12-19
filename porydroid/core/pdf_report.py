"""Informes PDF de Porydroid (individual y equipo).

Mismo contenido que los informes de texto (veredicto, métricas SE/OUT/CLEAN/THR,
drivers, riesgos, acción; equipo: criterios Ranker-X y veredicto Analista-Y),
maquetado en reportlab. El texto se ajusta por párrafos: nada se corta.

Si reportlab no está instalado, se usa un PDF mínimo de respaldo con el mismo texto
envuelto a 96 columnas.
"""
from __future__ import annotations

from io import BytesIO
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (Flowable, KeepTogether, Paragraph, SimpleDocTemplate,
                                    Spacer, Table, TableStyle)
    HAS_RL = True
except Exception:  # reportlab no disponible
    HAS_RL = False

# Paleta (infografía oscura: fucsia / naranja / melocotón)
NAVY = "#14082E"
PINK = "#E8168C"
ORANGE = "#E97B3F"
PEACH = "#FFCBA4"
INK = "#1B1B2F"
MUTED = "#6B6B80"
PANEL = "#F6F1F8"
ESTADO = {  # estado del criterio Ranker-X -> color
    "ok": "#2A9D8F", "atencion": "#E9C46A", "problema": "#C44536", "sin_datos": "#8A8A9A",
}
TEXTO_ESTADO = {"ok": "#1F7A6E", "atencion": "#9A6B00", "problema": "#C44536", "sin_datos": "#6B6B80"}
TONO = {"risky": ORANGE, "ok": "#2A9D8F", "bad": "#C44536", "strong": PINK}
MARGEN = 16 * mm
ANCHO = A4[0] - 2 * MARGEN if HAS_RL else 0


def _f(v: Any, nd: int = 1) -> str:
    if v is None or v == "":
        return "-"
    try:
        return f"{float(v):.{nd}f}"
    except (TypeError, ValueError):
        return str(v)


def _seguro(txt: Any) -> str:
    """Escapa el texto, pero conserva las etiquetas <b> y </b> que usa el informe."""
    import re
    partes = re.split(r"(</?b>)", str(txt))
    return "".join(p if p in ("<b>", "</b>") else escape(p) for p in partes)


def _p(txt: Any, size: float = 9, color: str = INK, bold: bool = False, lead: float = 12.5) -> Any:
    st = ParagraphStyle("x", fontName="Helvetica-Bold" if bold else "Helvetica",
                        fontSize=size, leading=lead, textColor=colors.HexColor(color))
    return Paragraph(_seguro(txt if txt is not None else "-"), st)


def _titulo(txt: str) -> Any:
    return _p(txt.upper(), 8.5, PINK, bold=True, lead=11)


class Barra(Flowable):
    """Barra horizontal etiquetada: label | barra con relleno proporcional | valor."""

    def __init__(self, label: str, valor: float, maximo: float, color: str = PINK, ancho: float = 0,
                 texto_valor: Optional[str] = None):
        super().__init__()
        self.label, self.valor, self.maximo = label, float(valor or 0), float(maximo or 1)
        self.color, self.texto_valor = color, texto_valor if texto_valor is not None else _f(valor, 0)
        self.width = ancho or ANCHO
        self.height = 11 * mm / 3 + 6

    def draw(self):
        c = self.canv
        h = self.height
        c.setFont("Helvetica", 8.5)
        c.setFillColor(colors.HexColor(INK))
        c.drawString(0, h / 2 - 3, self.label)
        x0, w_lab, w_val = 92, self.width - 92 - 36, 36
        bw = max(w_lab, 10)
        c.setFillColor(colors.HexColor("#E6DCEB"))
        c.rect(x0, h / 2 - 4, bw, 8, stroke=0, fill=1)
        frac = max(0.0, min(1.0, self.valor / self.maximo))
        c.setFillColor(colors.HexColor(self.color))
        c.rect(x0, h / 2 - 4, bw * frac, 8, stroke=0, fill=1)
        c.setFillColor(colors.HexColor(INK))
        c.setFont("Helvetica-Bold", 8.5)
        c.drawRightString(self.width, h / 2 - 3, self.texto_valor)


def _caja_kpi(etiqueta: str, valor: str, color: str) -> Table:
    t = Table([[_p(valor, 17, color, bold=True, lead=19)],
               [_p(etiqueta, 7.5, MUTED, lead=9)]],
              colWidths=[ANCHO / 5 - 4 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(PANEL)),
        ("LINEABOVE", (0, 0), (-1, 0), 2.2, colors.HexColor(color)),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _bloque(titulo: str, contenido: List[Any], color: str = PINK, ancho: float = 0) -> Table:
    filas = [[_titulo(titulo)]] + [[x] for x in contenido]
    t = Table(filas, colWidths=[ancho or ANCHO])
    t.setStyle(TableStyle([
        ("LINEBEFORE", (0, 0), (0, -1), 2.4, colors.HexColor(color)),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


def _chips(items: List[str], color: str = ORANGE, ancho: float = 0) -> Table:
    if not items:
        return _p("-", 8.5, MUTED)
    ancho = ancho or ANCHO
    celdas = [[_p(i, 7.5, "#FFFFFF", bold=True, lead=9)] for i in items]
    fila = [c[0] for c in celdas]
    t = Table([fila], colWidths=[ancho / max(len(items), 1)] * len(items))
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(color)),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LINEAFTER", (0, 0), (-2, -1), 1.5, colors.white),
    ]))
    return t


def _encabezado(canvas, doc, titulo: str, subtitulo: str) -> None:
    canvas.saveState()
    alto = 30 * mm
    canvas.setFillColor(colors.HexColor(NAVY))
    canvas.rect(0, A4[1] - alto, A4[0], alto, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor(PINK))
    canvas.rect(0, A4[1] - alto - 1.6 * mm, A4[0], 1.6 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 15)
    canvas.drawString(MARGEN, A4[1] - 14 * mm, titulo)
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor(PEACH))
    canvas.drawString(MARGEN, A4[1] - 21 * mm, subtitulo)
    canvas.setFillColor(colors.HexColor(MUTED))
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(MARGEN, 9 * mm, "Porydroid · TRE · datos del simulador y de Ranker-X")
    canvas.drawRightString(A4[0] - MARGEN, 9 * mm, f"Página {doc.page}")
    canvas.restoreState()


def _construir(path_buf: BytesIO, titulo: str, subtitulo: str, historia: List[Any]) -> bytes:
    doc = SimpleDocTemplate(path_buf, pagesize=A4, leftMargin=MARGEN, rightMargin=MARGEN,
                            topMargin=38 * mm, bottomMargin=16 * mm,
                            title=titulo, author="Porydroid")
    doc.build(historia, onFirstPage=lambda c, d: _encabezado(c, d, titulo, subtitulo),
              onLaterPages=lambda c, d: _encabezado(c, d, titulo, subtitulo))
    return path_buf.getvalue()


# ----------------------------------------------------------------- individual
def _historia_mon(sim: Dict[str, Any], a: Dict[str, Any]) -> List[Any]:
    fx = a.get("facts") or {}
    se = sim.get("SE%", fx.get("SE"))
    out = sim.get("OUT%", fx.get("OUT"))
    clean = sim.get("CLEAN%", fx.get("CLEAN"))
    thr = sim.get("THR%", fx.get("THR"))
    comp = fx.get("composite")
    tono = a.get("tone") or ""
    grado = a.get("grade_tag") or "-"
    h: List[Any] = []

    nombre = sim.get("pokemon") or sim.get("name") or "-"
    h.append(_p(nombre, 20, INK, bold=True, lead=24))
    h.append(_p(a.get("headline") or sim.get("verdict_headline") or "", 9.5, MUTED, lead=13))
    h.append(Spacer(1, 3 * mm))
    tono_color = TONO.get(tono, INK)
    h.append(Table([[_p(f"TONO {tono.upper() or '-'}", 8, "#FFFFFF", bold=True, lead=10),
                     _p(f"GRADO {grado}", 8, "#FFFFFF", bold=True, lead=10),
                     _p(f"SEASON {sim.get('season') or fx.get('season') or '-'} · "
                        f"{sim.get('total_teams') or '-'} equipos", 8, INK, lead=10)]],
                   colWidths=[38 * mm, 30 * mm, ANCHO - 68 * mm],
                   style=TableStyle([("BACKGROUND", (0, 0), (0, 0), colors.HexColor(tono_color)),
                                     ("BACKGROUND", (1, 0), (1, 0), colors.HexColor(NAVY)),
                                     ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                     ("TOPPADDING", (0, 0), (-1, -1), 3),
                                     ("BOTTOMPADDING", (0, 0), (-1, -1), 3)])))
    h.append(Spacer(1, 4 * mm))

    kpi = [_caja_kpi("SE · cobertura de tipo", _f(se), PINK),
           _caja_kpi("OUT · ventaja en careo", _f(out), ORANGE),
           _caja_kpi("CLEAN · cierre limpio", _f(clean), "#2A9D8F"),
           _caja_kpi("THR · amenaza del hard", _f(thr), "#C44536"),
           _caja_kpi("índice compuesto", _f(comp), NAVY)]
    h.append(Table([kpi], colWidths=[ANCHO / 5] * 5,
                   style=TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 2),
                                     ("RIGHTPADDING", (0, 0), (-1, -1), 2)])))
    h.append(Spacer(1, 5 * mm))

    # Columna izquierda: set y stats. Columna derecha: desglose OUT y cobertura.
    rol = sim.get("best_role") or {}
    set_items = [
        _p(f"<b>Rol:</b> {rol.get('name') or '-'}", 9, lead=12.5),
        _p(rol.get("reason") or "", 8, MUTED, lead=10.5),
        _p(f"<b>Objeto:</b> {sim.get('item') or '-'}", 9, lead=12.5),
        _p(f"<b>Habilidad:</b> {sim.get('ability_es') or sim.get('ability') or '-'}", 9, lead=12.5),
        _p(f"<b>Naturaleza:</b> {sim.get('nature_desc') or sim.get('nature') or '-'}", 9, lead=12.5),
    ]
    st = sim.get("user_stats") or {}
    etiquetas = [("h", "PS"), ("a", "Ataque"), ("d", "Defensa"), ("sa", "At. Esp."),
                 ("sd", "Def. Esp."), ("s", "Velocidad")]
    maximo = max([float(st.get(k) or 0) for k, _ in etiquetas] + [1])
    W_L, W_R = ANCHO * 0.52 - 4 * mm, ANCHO * 0.48 - 4 * mm
    stats_b = [Barra(nom, st.get(k), maximo, PINK, ancho=W_L) for k, nom in etiquetas if st.get(k) is not None]
    izq = _bloque("Set y stats finales", set_items + [Spacer(1, 2 * mm)] + stats_b, PINK, ancho=W_L)

    ob = sim.get("OUT_breakdown") or {}
    out_b = [Barra("Velocidad", ob.get("outspeed"), 100, ORANGE, ancho=W_R, texto_valor=_f(ob.get("outspeed"))),
             Barra("Daño", ob.get("outdamage"), 100, ORANGE, ancho=W_R, texto_valor=_f(ob.get("outdamage"))),
             Barra("Resistencia", ob.get("outbulk"), 100, ORANGE, ancho=W_R, texto_valor=_f(ob.get("outbulk")))]
    rc = sim.get("recommended_coverage") or {}
    cob = [_chips(rc.get("recommended") or [], ORANGE, ancho=W_R)]
    notas = [_p(n, 8, MUTED, lead=10.5) for n in (rc.get("notes") or [])]
    der = _bloque("Desglose OUT (% de careos ganados)", out_b + [Spacer(1, 2 * mm)] +
                  [_titulo("Cobertura recomendada")] + cob + notas, ORANGE, ancho=W_R)

    dos = Table([[izq, der]], colWidths=[ANCHO * 0.52, ANCHO * 0.48])
    dos.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("LEFTPADDING", (0, 0), (-1, -1), 0),
                             ("RIGHTPADDING", (0, 0), (0, 0), 8)]))
    h.append(dos)
    h.append(Spacer(1, 5 * mm))

    # Veredicto y acción
    veredicto = a.get("body") or sim.get("verdict") or "-"
    h.append(_bloque("Veredicto", [_p(veredicto, 9.5, INK, lead=13.5)], PINK))
    h.append(Spacer(1, 3 * mm))
    if a.get("action") or sim.get("verdict_action"):
        accion = a.get("action") or sim.get("verdict_action")
        caja = Table([[_p(f"<b>Acción:</b> {accion}", 9.5, INK, lead=13)]], colWidths=[ANCHO])
        caja.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(PEACH)),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 8),
                                  ("TOPPADDING", (0, 0), (-1, -1), 6),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        h.append(caja)
        h.append(Spacer(1, 4 * mm))

    drivers = [_p("• " + d, 9, lead=12.5) for d in (a.get("drivers") or [])] or [_p("-", 9, MUTED)]
    riesgos = [_p("• " + r, 9, lead=12.5) for r in (a.get("risks") or [])] or [_p("-", 9, MUTED)]
    dr = Table([[_bloque("Puntos a favor", drivers, "#2A9D8F", ancho=ANCHO / 2 - 3 * mm),
                  _bloque("Riesgos", riesgos, "#C44536", ancho=ANCHO / 2 - 3 * mm)]],
               colWidths=[ANCHO / 2, ANCHO / 2])
    dr.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    h.append(dr)
    h.append(Spacer(1, 5 * mm))

    # Amenazas principales
    amenazas = sim.get("top_threats") or []
    if amenazas:
        filas = [[_p("Rival", 8, "#FFFFFF", bold=True, lead=10), _p("Nv.", 8, "#FFFFFF", bold=True, lead=10),
                  _p("Eficacia", 8, "#FFFFFF", bold=True, lead=10), _p("Daño", 8, "#FFFFFF", bold=True, lead=10)]]
        for t in amenazas[:8]:
            filas.append([_p(t.get("enemy", "-"), 8.5), _p(t.get("level", "-"), 8.5),
                          _p(f"x{_f(t.get('best_eff'), 1)}", 8.5, bold=True),
                          _p(t.get("dmg", "-"), 8.5)])
        tabla = Table(filas, colWidths=[ANCHO * 0.42, ANCHO * 0.12, ANCHO * 0.18, ANCHO * 0.28], repeatRows=1)
        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(PANEL)]),
            ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDD4E6")),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        h.append(KeepTogether([_titulo("Amenazas principales del hard"), tabla]))
        h.append(Spacer(1, 4 * mm))

    # Efectos de objeto y habilidad
    efectos = sim.get("effects") or []
    if efectos:
        h.append(_bloque("Efectos", [_p(f"<b>{e.get('name', '-')}</b> ({ {'item': 'objeto', 'ability': 'habilidad', 'nature': 'naturaleza'}.get(e.get('kind'), e.get('kind') or 'efecto') }): "
                                         f"{e.get('text', '')}", 8.5, lead=12) for e in efectos], NAVY))
    return h


def mon_pdf_bytes(sim: Dict[str, Any], analyst: Optional[Dict[str, Any]] = None) -> bytes:
    sim = sim or {}
    a = analyst or sim.get("analyst") or {}
    titulo = "Informe individual"
    sub = f"{sim.get('pokemon') or sim.get('name') or '-'} · análisis individual"
    if HAS_RL:
        try:
            return _construir(BytesIO(), titulo, sub, _historia_mon(sim, a))
        except Exception:
            pass
    return _respaldo(["PORYDROID - INFORME INDIVIDUAL", "=" * 40] + _lineas_mon(sim, a))


# ----------------------------------------------------------------- equipo
def _fecha_txt() -> str:
    """Fecha como en el informe de texto: 14/12/2026, 2:47:57 p.m."""
    from datetime import datetime
    d = datetime.now()
    hora = d.strftime("%I:%M:%S").lstrip("0")
    return f"{d.strftime('%d/%m/%Y')}, {hora} {'a.m.' if d.hour < 12 else 'p.m.'}"


def _nat_en(nombre_es: str) -> str:
    """Naturaleza en español (TRE) -> nombre en inglés de Showdown (Alegre -> Jolly)."""
    try:
        from core import showdown as SD
        return SD._tables()["natures"].get(nombre_es, {}).get("en") or nombre_es
    except Exception:
        return nombre_es


def _showdown(entrada: List[Dict[str, Any]], miembros: List[Dict[str, Any]]) -> List[str]:
    """Bloques Showdown. Usa la entrada original (con EVs, naturaleza y movimientos) si llega;
    si no, reconstruye lo que haya en el análisis (sin naturaleza ni movimientos)."""
    bloques: List[str] = []
    if entrada:
        for m in entrada:
            if not m or not m.get("name"):
                continue
            lineas = [f"{m['name']}" + (f" @ {m['item']}" if m.get("item") else "")]
            if m.get("ability"):
                lineas.append(f"Ability: {m['ability']}")
            if m.get("level"):
                lineas.append(f"Level: {m['level']}")
            ev = m.get("evs") or {}
            if ev:
                nombres = {"hp": "HP", "atk": "Atk", "def": "Def", "spa": "SpA", "spd": "SpD", "spe": "Spe"}
                partes = [f"{v} {nombres[k]}" for k, v in ev.items() if v and k in nombres]
                if partes:
                    lineas.append("EVs: " + " / ".join(partes))
            if m.get("nature"):
                lineas.append(f"{_nat_en(m['nature'])} Nature")
            lineas += [f"- {mv}" for mv in (m.get("moves") or []) if mv]
            bloques.append("\n".join(lineas))
    else:
        for m in miembros:
            lineas = [f"{m.get('name')}" + (f" @ {m['item']}" if m.get("item") else "")]
            if m.get("ability"):
                lineas.append(f"Ability: {m['ability']}")
            if m.get("level"):
                lineas.append(f"Level: {m['level']}")
            bloques.append("\n".join(lineas))
    return bloques


def _caja_mono(texto: str) -> Table:
    from reportlab.lib.styles import ParagraphStyle as _PS
    st = _PS("mono", fontName="Courier", fontSize=7.8, leading=9.6, textColor=colors.HexColor(INK))
    partes = [Paragraph(escape(bloque).replace("\n", "<br/>"), st) for bloque in texto.split("\n\n")]
    filas = []
    for k, pz in enumerate(partes):
        filas.append([pz])
        if k < len(partes) - 1:
            filas.append([Spacer(1, 4)])
    t = Table(filas, colWidths=[ANCHO])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(PANEL)),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 2),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t


def _lista(items: List[str], color: str = INK) -> List[Any]:
    return [_p("• " + x, 9, color, lead=12.5) for x in items] or [_p("-", 9, MUTED)]


def _historia_team(sim: Dict[str, Any], a: Dict[str, Any], r: Dict[str, Any],
                   entrada: Optional[List[Dict[str, Any]]]) -> List[Any]:
    h: List[Any] = []
    es_individual = ((r or {}).get("evaluacion") or {}).get("objetivo") in ("pokemon", "individual")
    if es_individual:
        return _historia_ranker_individual(r)

    miembros = sim.get("members") or []
    scores = {m.get("name"): m for m in (sim.get("member_scores") or [])}
    tam = sim.get("team_size") or len(miembros)
    fecha = _fecha_txt()
    temporada = sim.get("season") or (a.get("facts") or {}).get("season") or "ALL"

    h.append(_p(f"Fecha: {fecha}", 8.5, MUTED, lead=11))
    h.append(_p(f"Temporada: {temporada}", 8.5, MUTED, lead=11))
    h.append(Spacer(1, 3 * mm))

    # 1) Plantilla Showdown
    h.append(_titulo("Plantilla Showdown"))
    bloques = _showdown(entrada or [], miembros)
    if bloques:
        h.append(_caja_mono("\n\n".join(bloques)))
    else:
        h.append(_p("-", 9, MUTED))
    h.append(Spacer(1, 4 * mm))

    # 2) Resumen numérico
    grado = sim.get("grade") or "-"
    score = sim.get("score")
    se, out, clean, thr = (sim.get("team_SE%"), sim.get("team_OUT%"), sim.get("team_CLEAN%"), sim.get("team_THR%"))
    v6 = sim.get("v6_winrate")
    v6n = sim.get("v6_sample_size")
    v6w = sim.get("v6_wins")
    kpi = [_caja_kpi("score", f"{_f(score)} · {grado}", NAVY),
           _caja_kpi("SE%", _f(se), PINK),
           _caja_kpi("OUT%", _f(out), ORANGE),
           _caja_kpi("CLEAN%", _f(clean), "#2A9D8F"),
           _caja_kpi("THR%", _f(thr), "#C44536")]
    bloque_resumen = [_titulo("Resumen numérico"),
                      Table([kpi], colWidths=[ANCHO / 5] * 5,
                            style=TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2)]))]
    lineas = []
    if v6 is not None:
        lineas.append(f"6v6 AI: {_f(v6, 0)}% ({v6w or '-'}/{v6n or '-'} combates muestra)")
    if tam is not None and tam < 6:
        lineas.append(f"Equipo incompleto ({tam}/6): el score y la muestra 6v6 cambian al completar el roster.")
    for l in lineas:
        bloque_resumen.append(_p(l, 8.5, MUTED, lead=11))
    h.append(KeepTogether(bloque_resumen))
    h.append(Spacer(1, 4 * mm))

    # 3) Veredicto y "por qué usarlo"
    h.append(_bloque("Veredicto", [_p(sim.get("verdict") or a.get("body") or "-", 9.5, lead=13.5)], PINK))
    h.append(Spacer(1, 3 * mm))
    accion = sim.get("verdict_action") or a.get("action")
    if accion:
        caja = Table([[_p(f"<b>Acción:</b> {accion}", 9.5, lead=13)]], colWidths=[ANCHO])
        caja.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(PEACH)),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 8),
                                  ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        h.append(caja)
        h.append(Spacer(1, 3 * mm))
    if sim.get("why_use"):
        h.append(_bloque("Por qué usarlo en TRE", [_p(sim["why_use"], 9, lead=12.5)], ORANGE))
        h.append(Spacer(1, 3 * mm))

    # 4) Fortalezas y debilidades (dos columnas)
    fort = _bloque("Fortalezas", _lista(sim.get("strengths") or [], INK), "#2A9D8F", ancho=ANCHO / 2 - 3 * mm)
    deb = _bloque("Debilidades / riesgos", _lista(sim.get("weaknesses") or [], INK), "#C44536", ancho=ANCHO / 2 - 3 * mm)
    dos = Table([[fort, deb]], colWidths=[ANCHO / 2, ANCHO / 2])
    dos.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    h.append(dos)
    h.append(Spacer(1, 4 * mm))

    # 5) Por miembro
    entrada_por_nombre = {m.get("name"): m for m in (entrada or []) if m}
    if miembros or scores:
        h.append(_titulo("Por miembro"))
        for k, m in enumerate(miembros, start=1):
            nombre = m.get("name") or "-"
            e = entrada_por_nombre.get(nombre, {})
            sc = scores.get(nombre, {})
            nivel = m.get("level") or e.get("level") or "-"
            nat = e.get("nature") or "-"
            hab = m.get("ability") or sc.get("ability") or "-"
            obj = m.get("item") or sc.get("item") or "-"
            cab = _p(f"<b>{k}. {nombre}</b> | Nv {nivel} | {nat} | {hab} | {obj}", 9, lead=12.5)
            met = _p(f"SE {_f(sc.get('SE%'))} · OUT {_f(sc.get('OUT%'))} · CLEAN {_f(sc.get('CLEAN%'))} · THR {_f(sc.get('THR%'))}",
                     8, MUTED, lead=10.5)
            cov_txt = sc.get("coverage_suggested") or ""
            cov = _p("Cobertura: " + (cov_txt if cov_txt else "-"), 8, MUTED, lead=10.5)
            h.append(KeepTogether([cab, met, cov, Spacer(1, 2.5 * mm)]))
        h.append(Spacer(1, 2 * mm))

    # 6) Amenazas residuales
    amen = sim.get("residual_threats") or []
    if amen:
        items = [f"{t.get('enemy')} Nv.{t.get('level')} (amenaza a {t.get('threatened_members')} del equipo)"
                 for t in amen[:10]]
        h.append(_bloque("Amenazas residuales", _lista(items, INK), "#C44536"))
        h.append(Spacer(1, 4 * mm))

    # 7) Ranker-X, si el análisis trae su evaluación
    ev = (r or {}).get("evaluacion")
    if ev and ev.get("criterios"):
        h.append(_titulo("Criterios de Ranker-X"))
        filas = [[_p("Criterio", 8, "#FFFFFF", bold=True, lead=10), _p("Estado", 8, "#FFFFFF", bold=True, lead=10),
                  _p("Pts.", 8, "#FFFFFF", bold=True, lead=10), _p("Afirmación principal", 8, "#FFFFFF", bold=True, lead=10)]]
        for c in ev["criterios"]:
            est = c.get("estado", "sin_datos")
            af = (c.get("afirmaciones") or [{}])[0].get("texto", "")
            filas.append([_p(c.get("nombre") or c.get("id", ""), 8.5, bold=True),
                          _p(est.replace("_", " ").upper(), 7.5, TEXTO_ESTADO.get(est, "#6B6B80"), bold=True, lead=9),
                          _p("-" if c.get("puntuacion") is None else c.get("puntuacion"), 8.5), _p(af, 8)])
        t = Table(filas, colWidths=[ANCHO * 0.22, ANCHO * 0.16, ANCHO * 0.08, ANCHO * 0.54], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(PANEL)]),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        h.append(t)
    return h


def _historia_ranker_individual(r: Dict[str, Any]) -> List[Any]:
    """Informe de un solo Pokémon evaluado por Ranker-X (formato de criterios)."""
    criterios, veredicto, _ = _criterios_ranker(r or {})
    h: List[Any] = [_p("Pokémon", 20, INK, bold=True, lead=24),
                    _p(veredicto.get("resumen") or "", 9.5, MUTED, lead=13), Spacer(1, 4 * mm)]
    nivel = veredicto.get("nivel")
    if nivel:
        etiqueta = {"ok": "Sin problemas", "atencion": "Puntos a revisar", "problema": "Problemas",
                    "sin_datos": "Sin datos"}.get(nivel, nivel)
        h.append(Table([[_p(f"RANKER-X · {etiqueta.upper()}", 8.5, "#FFFFFF", bold=True, lead=10)]],
                       colWidths=[ANCHO],
                       style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(ESTADO.get(nivel, "#8A8A9A"))),
                                         ("LEFTPADDING", (0, 0), (-1, -1), 8),
                                         ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)])))
        h.append(Spacer(1, 3 * mm))
    filas = [[_p("Criterio", 8, "#FFFFFF", bold=True, lead=10), _p("Estado", 8, "#FFFFFF", bold=True, lead=10),
              _p("Pts.", 8, "#FFFFFF", bold=True, lead=10), _p("Afirmación principal", 8, "#FFFFFF", bold=True, lead=10)]]
    for c in criterios:
        est = c.get("estado", "sin_datos")
        af = (c.get("afirmaciones") or [{}])[0].get("texto", "")
        filas.append([_p(c.get("nombre") or c.get("id", ""), 8.5, bold=True),
                      _p(est.replace("_", " ").upper(), 7.5, TEXTO_ESTADO.get(est, "#6B6B80"), bold=True, lead=9),
                      _p("-" if c.get("puntuacion") is None else c.get("puntuacion"), 8.5), _p(af, 8)])
    t = Table(filas, colWidths=[ANCHO * 0.22, ANCHO * 0.16, ANCHO * 0.08, ANCHO * 0.54], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(PANEL)]),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    h.append(t)
    return h


def team_pdf_bytes(sim: Dict[str, Any], analyst: Optional[Dict[str, Any]] = None,
                   ranker: Optional[Dict[str, Any]] = None,
                   entrada: Optional[List[Dict[str, Any]]] = None) -> bytes:
    sim = sim or {}
    a = analyst or sim.get("analyst") or {}
    r = ranker or sim.get("ranker") or {}
    ev = (r or {}).get("evaluacion") or {}
    individual = ev.get("objetivo") in ("pokemon", "individual")
    titulo = "Informe individual" if individual else "Informe de equipo (TRE)"
    sub = "Ranker-X" if individual else "Porydroid · análisis de equipo"
    if HAS_RL:
        try:
            return _construir(BytesIO(), titulo, sub, _historia_team(sim, a, r, entrada))
        except Exception:
            pass
    return _respaldo(["PORYDROID - INFORME DE EQUIPO", "=" * 40] + _lineas_team(sim, a, r))


# ----------------------------------------------------------------- respaldo sin reportlab
def _lineas_mon(sim: Dict[str, Any], a: Dict[str, Any]) -> List[str]:
    fx = a.get("facts") or {}
    out = [f"Pokemon: {sim.get('pokemon') or sim.get('name') or '-'}",
           f"SE {_f(sim.get('SE%', fx.get('SE')))}  OUT {_f(sim.get('OUT%', fx.get('OUT')))}  "
           f"CLEAN {_f(sim.get('CLEAN%', fx.get('CLEAN')))}  THR {_f(sim.get('THR%', fx.get('THR')))}",
           f"Tono: {a.get('tone') or '-'}  Grado: {a.get('grade_tag') or '-'}", "",
           "Veredicto:", str(a.get("body") or sim.get("verdict") or "-"), ""]
    out += [f"  * {d}" for d in (a.get("drivers") or [])]
    out += [f"  ! {r}" for r in (a.get("risks") or [])]
    if a.get("action"):
        out += ["", f"Accion: {a['action']}"]
    return out


def _lineas_team(sim: Dict[str, Any], a: Dict[str, Any], r: Dict[str, Any]) -> List[str]:
    _, veredicto, _ = _criterios_ranker(r or {})
    out = [f"Ranker-X: {veredicto.get('nivel') or r.get('grade') or '-'}",
           str(veredicto.get("resumen") or r.get("verdict") or ""), "", f"Analista-Y: {a.get('headline') or ''}",
           str(a.get("body") or "")]
    if a.get("action"):
        out.append(f"Accion: {a['action']}")
    return out


def _respaldo(lineas: List[str]) -> bytes:
    """PDF mínimo sin reportlab: texto envuelto, varias páginas, Helvetica estándar."""
    import textwrap
    def esc(s: str) -> str:
        s = "".join(ch if ord(ch) < 128 else "?" for ch in s)
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    ajustadas: List[str] = []
    for l in lineas:
        ajustadas += textwrap.wrap(l, 96) or [""]
    paginas: List[List[str]] = [ajustadas[i:i + 58] for i in range(0, len(ajustadas), 58)] or [[""]]
    objs: List[bytes] = []
    n_pag = len(paginas)
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(n_pag))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n_pag} >>".encode())
    fuente_id = 3 + 2 * n_pag
    for i, pag in enumerate(paginas):
        cont_id = 4 + 2 * i
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                    f"/Contents {cont_id} 0 R /Resources << /Font << /F1 {fuente_id} 0 R >> >> >>".encode())
        partes = ["BT /F1 10 Tf 40 800 Td 13 TL"]
        for j, l in enumerate(pag):
            partes.append(("(%s) Tj" if j == 0 else "T* (%s) Tj") % esc(l))
        partes.append("ET")
        flujo = "\n".join(partes).encode("latin-1", "replace")
        objs.append(b"<< /Length %d >>\nstream\n" % len(flujo) + flujo + b"\nendstream")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = BytesIO()
    out.write(b"%PDF-1.4\n")
    offs = []
    for i, o in enumerate(objs, start=1):
        offs.append(out.tell())
        out.write(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for o in offs:
        out.write(b"%010d 00000 n \n" % o)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return out.getvalue()
