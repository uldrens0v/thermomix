# -*- coding: utf-8 -*-
"""
Genera el PDF de la Sección 4 — Diseño del Proyecto / Estructura Tecnológica
del TFG: Asistente conversacional Thermomix-Alexa con Cookidoo.
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import (HexColor, white, black, Color,
                                  lightgrey, darkblue, grey)
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, HRFlowable,
                                KeepTogether)
from reportlab.graphics.shapes import (Drawing, Rect, String, Line, Polygon,
                                       Circle, Group)
from reportlab.graphics import renderPDF
import datetime

# ─── Colores corporativos ───────────────────────────────────────────────────
C_PRIMARY   = HexColor("#1a3a5c")   # azul marino
C_ACCENT    = HexColor("#e8702a")   # naranja Thermomix
C_LIGHT     = HexColor("#f0f4f8")   # fondo gris muy claro
C_MID       = HexColor("#5b8db8")   # azul medio
C_BORDER    = HexColor("#c8d8e8")   # borde tabla
C_GREEN     = HexColor("#2e7d32")
C_RED       = HexColor("#c62828")
C_YELLOW    = HexColor("#f9a825")

W, H = A4  # 595.27 x 841.89 pts

# ─── Documento ──────────────────────────────────────────────────────────────
def make_doc(path):
    doc = SimpleDocTemplate(
        path,
        pagesize=A4,
        leftMargin=2.5*cm, rightMargin=2.5*cm,
        topMargin=3.0*cm,  bottomMargin=2.5*cm,
        title="Sección 4 — Diseño del Proyecto",
        author="Andrés Carrero Fraile",
    )
    return doc

# ─── Estilos ────────────────────────────────────────────────────────────────
def make_styles():
    ss = getSampleStyleSheet()

    def add(name, **kw):
        kw.setdefault("fontName", "Helvetica")
        kw.setdefault("textColor", black)
        ss.add(ParagraphStyle(name=name, **kw))
        return ss[name]

    add("H0", fontName="Helvetica-Bold", fontSize=22, leading=28,
        textColor=C_PRIMARY, spaceBefore=0, spaceAfter=12, alignment=TA_LEFT)

    add("H1", fontName="Helvetica-Bold", fontSize=14, leading=18,
        textColor=C_PRIMARY, spaceBefore=18, spaceAfter=6)

    add("H2", fontName="Helvetica-Bold", fontSize=11, leading=15,
        textColor=C_ACCENT, spaceBefore=12, spaceAfter=4)

    add("H3", fontName="Helvetica-BoldOblique", fontSize=10, leading=13,
        textColor=C_MID, spaceBefore=8, spaceAfter=3)

    add("Body", fontSize=10, leading=14, alignment=TA_JUSTIFY,
        spaceBefore=3, spaceAfter=3)

    add("MyBullet", fontSize=10, leading=14, leftIndent=14,
        bulletIndent=4, spaceAfter=2)

    add("MyCode", fontName="Courier", fontSize=8.5, leading=12,
        backColor=C_LIGHT, leftIndent=12, rightIndent=0,
        spaceBefore=4, spaceAfter=4)

    add("Caption", fontSize=8.5, leading=11, textColor=grey,
        alignment=TA_CENTER, spaceBefore=2, spaceAfter=8)

    add("TH", fontName="Helvetica-Bold", fontSize=9, leading=12,
        textColor=white, alignment=TA_CENTER)

    add("TD", fontSize=9, leading=12, alignment=TA_LEFT)

    add("Portada_Subtit", fontName="Helvetica", fontSize=13, leading=18,
        textColor=C_MID, spaceBefore=4, spaceAfter=4)

    return ss

# ─── Helpers ────────────────────────────────────────────────────────────────
def hrule(color=C_BORDER, width=1, spaceA=6, spaceB=6):
    return HRFlowable(width="100%", thickness=width, color=color,
                      spaceAfter=spaceB, spaceBefore=spaceA)

def bullet(text, s):
    return Paragraph(f"• {text}", s["MyBullet"])

def h1(text, s): return Paragraph(text, s["H1"])
def h2(text, s): return Paragraph(text, s["H2"])
def h3(text, s): return Paragraph(text, s["H3"])
def body(text, s): return Paragraph(text, s["Body"])
def caption(text, s): return Paragraph(text, s["Caption"])
def code(text, s): return Paragraph(text.replace(" ", "&nbsp;"), s["MyCode"])
def sp(n=8): return Spacer(1, n)

# ─── Tabla genérica ─────────────────────────────────────────────────────────
def make_table(data, col_widths, header_rows=1, style_extra=None):
    ts = [
        ("BACKGROUND", (0,0), (-1, header_rows-1), C_PRIMARY),
        ("TEXTCOLOR",  (0,0), (-1, header_rows-1), white),
        ("FONTNAME",   (0,0), (-1, header_rows-1), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,-1), 9),
        ("LEADING",    (0,0), (-1,-1), 12),
        ("ALIGN",      (0,0), (-1,-1), "LEFT"),
        ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, header_rows), (-1,-1), [white, C_LIGHT]),
        ("GRID",       (0,0), (-1,-1), 0.5, C_BORDER),
        ("LEFTPADDING",  (0,0), (-1,-1), 6),
        ("RIGHTPADDING", (0,0), (-1,-1), 6),
        ("TOPPADDING",   (0,0), (-1,-1), 4),
        ("BOTTOMPADDING",(0,0), (-1,-1), 4),
    ]
    if style_extra:
        ts.extend(style_extra)
    t = Table(data, colWidths=col_widths)
    t.setStyle(TableStyle(ts))
    return t

# ════════════════════════════════════════════════════════════════════════════
# DIAGRAMAS (RL graphics)
# ════════════════════════════════════════════════════════════════════════════

def box(d, x, y, w, h, fill=C_MID, label="", sublabel="", fontsize=8):
    """Rectángulo con texto centrado."""
    d.add(Rect(x, y, w, h, fillColor=fill, strokeColor=C_PRIMARY,
               strokeWidth=0.8, rx=4, ry=4))
    mid_x = x + w/2
    mid_y = y + h/2
    if sublabel:
        d.add(String(mid_x, mid_y + 3, label,
                     fontName="Helvetica-Bold", fontSize=fontsize,
                     fillColor=white, textAnchor="middle"))
        d.add(String(mid_x, mid_y - 8, sublabel,
                     fontName="Helvetica", fontSize=fontsize-1,
                     fillColor=HexColor("#ddeeff"), textAnchor="middle"))
    else:
        d.add(String(mid_x, mid_y - 4, label,
                     fontName="Helvetica-Bold", fontSize=fontsize,
                     fillColor=white, textAnchor="middle"))

def arrow_h(d, x1, y, x2, color=C_PRIMARY):
    """Flecha horizontal."""
    d.add(Line(x1, y, x2, y, strokeColor=color, strokeWidth=1.2))
    # punta
    dx = 5 if x2 > x1 else -5
    d.add(Polygon([x2, y, x2-dx, y+3, x2-dx, y-3],
                  fillColor=color, strokeColor=color, strokeWidth=0))

def arrow_v(d, x, y1, y2, color=C_PRIMARY):
    """Flecha vertical."""
    d.add(Line(x, y1, x, y2, strokeColor=color, strokeWidth=1.2))
    dy = 5 if y2 < y1 else -5
    d.add(Polygon([x, y2, x-3, y2-dy, x+3, y2-dy],
                  fillColor=color, strokeColor=color, strokeWidth=0))

def label_arrow(d, x, y, text, fs=7):
    d.add(String(x, y, text, fontName="Helvetica", fontSize=fs,
                 fillColor=C_PRIMARY, textAnchor="middle"))

# ─── Diagrama 1: Arquitectura de componentes ────────────────────────────────
def diag_arquitectura():
    W_d, H_d = 480, 200
    d = Drawing(W_d, H_d)
    d.add(Rect(0, 0, W_d, H_d, fillColor=HexColor("#f8fbff"),
               strokeColor=C_BORDER, strokeWidth=0.5))

    # Cajas (x, y, w, h)
    bw, bh = 78, 42
    gap = 14
    total = 5*bw + 4*gap
    x0 = (W_d - total) / 2
    cy = H_d/2 - bh/2

    positions = [x0 + i*(bw+gap) for i in range(5)]
    labels = ["Alexa\nSkill", "Lambda\nNode.js", "ngrok\nTúnel",
              "FastAPI\nalexa_server", "PostgreSQL\nCatálogo"]
    colors_b = [HexColor("#0e6251"), HexColor("#1a5276"), C_MID,
                C_ACCENT, C_PRIMARY]

    for i, (px, lbl, col) in enumerate(zip(positions, labels, colors_b)):
        lines = lbl.split("\n")
        d.add(Rect(px, cy, bw, bh, fillColor=col, strokeColor=C_PRIMARY,
                   strokeWidth=0.8, rx=4, ry=4))
        d.add(String(px+bw/2, cy+bh/2+2, lines[0],
                     fontName="Helvetica-Bold", fontSize=8,
                     fillColor=white, textAnchor="middle"))
        d.add(String(px+bw/2, cy+bh/2-9, lines[1],
                     fontName="Helvetica", fontSize=7,
                     fillColor=HexColor("#ddeeff"), textAnchor="middle"))

    # Flechas entre cajas
    arrow_labels = ["HTTPS/JSON", "HTTPS POST", "proxy", "SQL"]
    for i in range(4):
        x1 = positions[i] + bw
        x2 = positions[i+1]
        mid = (x1+x2)/2
        ymid = cy + bh/2
        arrow_h(d, x1, ymid, x2)
        d.add(String(mid, ymid+5, arrow_labels[i],
                     fontName="Helvetica", fontSize=6.5,
                     fillColor=C_PRIMARY, textAnchor="middle"))

    # Nota: cookidoo-api
    cx_api = positions[1]+bw/2
    d.add(Rect(positions[1]-2, cy-42, bw+4, 30, fillColor=HexColor("#fef9e7"),
               strokeColor=C_YELLOW, strokeWidth=0.7, rx=3, ry=3))
    d.add(String(cx_api, cy-20, "cookidoo-api",
                 fontName="Helvetica-Bold", fontSize=7.5,
                 fillColor=HexColor("#7d6608"), textAnchor="middle"))
    d.add(String(cx_api, cy-31, "(guardar receta)",
                 fontName="Helvetica", fontSize=6.5,
                 fillColor=HexColor("#7d6608"), textAnchor="middle"))
    arrow_v(d, cx_api, cy, cy-12, color=C_YELLOW)

    # Usuario con icono
    ux = positions[0]-52
    uy = cy+5
    d.add(Circle(ux+14, uy+28, 9, fillColor=HexColor("#0e6251"),
                 strokeColor=C_PRIMARY, strokeWidth=0.5))
    d.add(Rect(ux+5, uy, 18, 18, fillColor=HexColor("#0e6251"),
               strokeColor=C_PRIMARY, strokeWidth=0.5, rx=2, ry=2))
    d.add(String(ux+14, uy-8, "Usuario\n(voz)", fontName="Helvetica",
                 fontSize=7, fillColor=C_PRIMARY, textAnchor="middle"))
    arrow_h(d, ux+32, cy+bh/2, positions[0], color=C_GREEN)
    d.add(String(ux+42, cy+bh/2+5, "voz",
                 fontName="Helvetica", fontSize=6.5,
                 fillColor=C_GREEN, textAnchor="middle"))

    # Cookidoo cloud a la derecha
    rx_c = positions[4]+bw+gap
    d.add(Rect(rx_c, cy, 62, bh, fillColor=HexColor("#154360"),
               strokeColor=C_PRIMARY, strokeWidth=0.8, rx=4, ry=4))
    d.add(String(rx_c+31, cy+bh/2+2, "Cookidoo",
                 fontName="Helvetica-Bold", fontSize=8,
                 fillColor=white, textAnchor="middle"))
    d.add(String(rx_c+31, cy+bh/2-9, "API (guardar)",
                 fontName="Helvetica", fontSize=7,
                 fillColor=HexColor("#aec6cf"), textAnchor="middle"))
    arrow_h(d, positions[1]+bw/2, cy-12, rx_c+31,
            color=C_YELLOW)

    return d

# ─── Diagrama 2: E/R simplificado ───────────────────────────────────────────
def diag_er():
    W_d, H_d = 460, 220
    d = Drawing(W_d, H_d)
    d.add(Rect(0, 0, W_d, H_d, fillColor=HexColor("#f8fbff"),
               strokeColor=C_BORDER, strokeWidth=0.5))

    def entity(x, y, w, h, name, fields):
        # Cabecera
        d.add(Rect(x, y+h-22, w, 22, fillColor=C_PRIMARY,
                   strokeColor=C_PRIMARY, strokeWidth=0, rx=3, ry=3))
        d.add(String(x+w/2, y+h-14, name,
                     fontName="Helvetica-Bold", fontSize=9,
                     fillColor=white, textAnchor="middle"))
        # Cuerpo
        d.add(Rect(x, y, w, h-22, fillColor=white,
                   strokeColor=C_BORDER, strokeWidth=0.8))
        for i, f in enumerate(fields):
            fy = y + h - 22 - 14*(i+1)
            d.add(String(x+6, fy, f, fontName="Courier", fontSize=7.5,
                         fillColor=C_PRIMARY, textAnchor="start"))

    entity(30, 100, 130, 110, "recipes",
           ["PK id TEXT", "name TEXT", "total_time INT",
            "active_time INT", "difficulty TEXT",
            "serving_size INT", "raw_json JSONB"])

    entity(170, 60, 140, 100, "recipe_ingredients",
           ["FK recipe_id TEXT", "FK ingredient_id INT",
            "description TEXT",
            "PK (recipe_id, ingredient_id)"])

    entity(330, 110, 120, 80, "ingredients",
           ["PK id SERIAL", "lemma_canonical TEXT",
            "name_display TEXT", "name_normalized TEXT"])

    entity(30, 10, 130, 70, "ingredient_edges",
           ["child_lemma TEXT", "parent_lemma TEXT",
            "relation TEXT", "PK (child,parent,rel)"])

    # Relaciones
    # recipes → recipe_ingredients
    d.add(Line(160, 155, 170, 120, strokeColor=C_ACCENT, strokeWidth=1.2))
    d.add(String(145, 145, "1", fontName="Helvetica-Bold", fontSize=9,
                 fillColor=C_ACCENT, textAnchor="middle"))
    d.add(String(175, 125, "N", fontName="Helvetica-Bold", fontSize=9,
                 fillColor=C_ACCENT, textAnchor="middle"))

    # ingredients → recipe_ingredients
    d.add(Line(330, 150, 310, 120, strokeColor=C_ACCENT, strokeWidth=1.2))
    d.add(String(345, 155, "1", fontName="Helvetica-Bold", fontSize=9,
                 fillColor=C_ACCENT, textAnchor="middle"))
    d.add(String(315, 125, "N", fontName="Helvetica-Bold", fontSize=9,
                 fillColor=C_ACCENT, textAnchor="middle"))

    # ingredients → ingredient_edges
    d.add(Line(330, 130, 200, 55, strokeColor=C_MID, strokeWidth=1,
               strokeDashArray=[3,3]))
    d.add(String(260, 100, "ontología", fontName="Helvetica-Oblique",
                 fontSize=7, fillColor=C_MID, textAnchor="middle"))

    return d

# ─── Diagrama 3: Diagrama de despliegue ─────────────────────────────────────
def diag_despliegue():
    W_d, H_d = 480, 210
    d = Drawing(W_d, H_d)
    d.add(Rect(0, 0, W_d, H_d, fillColor=HexColor("#f8fbff"),
               strokeColor=C_BORDER, strokeWidth=0.5))

    def nodo(x, y, w, h, name, items, col=C_PRIMARY):
        d.add(Rect(x, y, w, h, fillColor=HexColor("#e8f0f8"),
                   strokeColor=col, strokeWidth=1.2, rx=3, ry=3))
        # Cabecera nodo UML: dos rectángulos esquina superior izquierda
        d.add(Rect(x+3, y+h-12, 18, 9, fillColor=col,
                   strokeColor=col, strokeWidth=0.5))
        d.add(Rect(x+8, y+h-18, 18, 9, fillColor=col,
                   strokeColor=col, strokeWidth=0.5))
        d.add(String(x+w/2, y+h-22, name,
                     fontName="Helvetica-Bold", fontSize=8.5,
                     fillColor=col, textAnchor="middle"))
        for i, item in enumerate(items):
            iy = y + h - 34 - 13*i
            d.add(Rect(x+8, iy-2, w-16, 12, fillColor=white,
                       strokeColor=C_BORDER, strokeWidth=0.5, rx=2, ry=2))
            d.add(String(x+w/2, iy+1, item,
                         fontName="Helvetica", fontSize=7.5,
                         fillColor=C_PRIMARY, textAnchor="middle"))

    # Nodos
    nodo(10,  120, 130, 80, "PC Desarrollo\n(Windows 11)",
         ["Python 3.14", "FastAPI+Uvicorn", "Docker (Postgres)"])
    nodo(10,  20,  130, 80, "Docker Container",
         ["Postgres 17-alpine", "Puerto 5433"])
    nodo(165, 120, 130, 80, "ngrok Cloud",
         ["Túnel HTTPS", "Subdominio fijo", "ngrok-free.dev"])
    nodo(165, 20,  130, 80, "AWS (eu-west-1)",
         ["Lambda Node.js 20", "Alexa Trigger", "IAM Role"])
    nodo(320, 70,  150, 80, "Cookidoo / Vorwerk",
         ["API pública", "Endpoint recipes", "Cuenta usuario"])

    # Comunicaciones
    # PC ↔ ngrok
    arrow_h(d, 140, 160, 165)
    d.add(String(152, 168, "HTTP :8000", fontName="Helvetica",
                 fontSize=6.5, fillColor=C_PRIMARY, textAnchor="middle"))

    # ngrok ↔ AWS
    arrow_h(d, 295, 160, 165+130)
    d.add(String(327, 168, "HTTPS", fontName="Helvetica",
                 fontSize=6.5, fillColor=C_PRIMARY, textAnchor="middle"))

    # PC ↔ Docker (vertical)
    arrow_v(d, 75, 120, 100)
    d.add(String(95, 110, "psycopg", fontName="Helvetica",
                 fontSize=6.5, fillColor=C_PRIMARY, textAnchor="start"))

    # Lambda ↔ Cookidoo
    d.add(Line(295, 60, 320, 110, strokeColor=C_MID, strokeWidth=1))
    d.add(String(310, 85, "cookidoo-api", fontName="Helvetica",
                 fontSize=6.5, fillColor=C_MID, textAnchor="middle"))

    return d

# ─── Diagrama 4: Caso de uso — Consultar recetas ─────────────────────────────
def diag_caso_uso_consultar():
    W_d, H_d = 460, 200
    d = Drawing(W_d, H_d)
    d.add(Rect(0, 0, W_d, H_d, fillColor=HexColor("#f8fbff"),
               strokeColor=C_BORDER, strokeWidth=0.5))

    # Caja del sistema
    d.add(Rect(90, 20, 280, 160, fillColor=white,
               strokeColor=C_PRIMARY, strokeWidth=1.2, rx=3, ry=3))
    d.add(String(230, 175, "Sistema Thermomix-Alexa",
                 fontName="Helvetica-Bold", fontSize=9,
                 fillColor=C_PRIMARY, textAnchor="middle"))

    # Actor usuario (muñeco)
    ux, uy = 30, 90
    d.add(Circle(ux, uy+35, 10, fillColor=C_LIGHT, strokeColor=C_PRIMARY,
                 strokeWidth=1))
    d.add(Line(ux, uy+25, ux, uy+5, strokeColor=C_PRIMARY, strokeWidth=1.2))
    d.add(Line(ux, uy+18, ux-10, uy+8, strokeColor=C_PRIMARY, strokeWidth=1))
    d.add(Line(ux, uy+18, ux+10, uy+8, strokeColor=C_PRIMARY, strokeWidth=1))
    d.add(Line(ux, uy+5, ux-8, uy-8, strokeColor=C_PRIMARY, strokeWidth=1))
    d.add(Line(ux, uy+5, ux+8, uy-8, strokeColor=C_PRIMARY, strokeWidth=1))
    d.add(String(ux, uy-18, "Usuario", fontName="Helvetica", fontSize=8,
                 fillColor=C_PRIMARY, textAnchor="middle"))

    # Actor Cookidoo
    cx, cy2 = 430, 90
    d.add(Circle(cx, cy2+35, 10, fillColor=C_LIGHT, strokeColor=C_PRIMARY,
                 strokeWidth=1))
    d.add(Line(cx, cy2+25, cx, cy2+5, strokeColor=C_PRIMARY, strokeWidth=1.2))
    d.add(Line(cx, cy2+18, cx-10, cy2+8, strokeColor=C_PRIMARY, strokeWidth=1))
    d.add(Line(cx, cy2+18, cx+10, cy2+8, strokeColor=C_PRIMARY, strokeWidth=1))
    d.add(Line(cx, cy2+5, cx-8, cy2-8, strokeColor=C_PRIMARY, strokeWidth=1))
    d.add(Line(cx, cy2+5, cx+8, cy2-8, strokeColor=C_PRIMARY, strokeWidth=1))
    d.add(String(cx, cy2-18, "Cookidoo\nAPI", fontName="Helvetica", fontSize=8,
                 fillColor=C_PRIMARY, textAnchor="middle"))

    def use_case(x, y, w, h, label):
        d.add(Rect(x, y, w, h, fillColor=HexColor("#d6eaf8"),
                   strokeColor=C_MID, strokeWidth=0.8, rx=h//2, ry=h//2))
        lines = label.split("\n")
        base_y = y + h/2 + 4*(len(lines)-1)
        for i, ln in enumerate(lines):
            d.add(String(x+w/2, base_y - 12*i, ln,
                         fontName="Helvetica", fontSize=8,
                         fillColor=C_PRIMARY, textAnchor="middle"))

    use_case(100, 130, 170, 30, "Decir ingredientes\npor voz")
    use_case(100, 85,  170, 30, "Consultar recetas\ncompatibles")
    use_case(100, 40,  170, 30, "Guardar receta\nen Cookidoo")
    use_case(215, 130, 145, 28, "Normalizar y\ntokenizar texto")
    use_case(215, 80,  145, 28, "Matching por tiers\n(SQL + pg_trgm)")
    use_case(215, 32,  145, 28, "Añadir a colección\nvía cookidoo-api")

    # Líneas actor → CU
    for y_cu in [145, 100, 55]:
        d.add(Line(40, y_cu, 100, y_cu, strokeColor=C_PRIMARY, strokeWidth=0.8))

    # include arrows
    for y_cu in [145, 97, 46]:
        d.add(Line(270, y_cu, 215+145, y_cu, strokeColor=C_MID,
                   strokeWidth=0.7, strokeDashArray=[4,2]))

    # Cookidoo → guardar
    d.add(Line(360, 46, 420, 110, strokeColor=C_PRIMARY, strokeWidth=0.8))

    return d

# ════════════════════════════════════════════════════════════════════════════
# CONTENIDO
# ════════════════════════════════════════════════════════════════════════════
def build_story(s):
    story = []

    # ── PORTADA SECCIÓN ──────────────────────────────────────────────────────
    story.append(Spacer(1, 1.5*cm))
    story.append(Paragraph("Proyecto TFG", s["Portada_Subtit"]))
    story.append(Paragraph(
        "Asistente conversacional Thermomix-Alexa con Cookidoo", s["H0"]))
    story.append(hrule(C_ACCENT, 2))
    story.append(sp(4))
    story.append(Paragraph(
        "<b>4. DISEÑO DEL PROYECTO — ESTRUCTURA TECNOLÓGICA</b>", s["H1"]))
    story.append(Paragraph(
        "Autor: Andrés Carrero Fraile &nbsp;·&nbsp; "
        f"Fecha: {datetime.date.today().strftime('%d/%m/%Y')}", s["Body"]))
    story.append(sp(16))

    # ── 4.1 Definición de la solución ───────────────────────────────────────
    story.append(h1("4.1 Definición de la solución", s))
    story.append(hrule())
    story.append(body(
        "El proyecto consiste en construir un <b>asistente conversacional por voz</b> "
        "integrado con la plataforma Thermomix/Cookidoo. El usuario verbaliza los "
        "ingredientes de que dispone y el sistema devuelve recetas oficiales de "
        "Cookidoo compatibles con esa despensa; a continuación puede guardar la "
        "receta elegida directamente en su cuenta.", s))
    story.append(sp(6))

    story.append(h2("Tipo de proyecto", s))
    data = [
        [Paragraph("<b>Dimensión</b>", s["TH"]),
         Paragraph("<b>Tecnología / ámbito</b>", s["TH"]),
         Paragraph("<b>Aplica</b>", s["TH"])],
        ["Desarrollo software", "Python (FastAPI, psycopg, asyncio), Node.js (Lambda)", "✔"],
        ["Implementación de BBDD", "PostgreSQL 17 con modelo relacional normalizado", "✔"],
        ["Implantación de software", "Alexa Skill, AWS Lambda, ngrok, Docker", "✔"],
    ]
    story.append(make_table(data, [7.5*cm, 8*cm, 1.5*cm]))
    story.append(sp(10))

    story.append(h2("Descripción funcional del pipeline", s))
    story.append(body(
        "El flujo completo es: <b>Alexa Skill → AWS Lambda (Node.js) → ngrok → "
        "FastAPI (Python) → PostgreSQL</b>. El motor de matching traduce la frase "
        "libre del usuario a lemmas canónicos de ingredientes y ejecuta una consulta "
        "SQL en tres tiers de similitud (exacto, variante, derivado) con fallback "
        "fuzzy (<i>pg_trgm</i>). La escritura en Cookidoo se realiza mediante la "
        "librería <i>cookidoo-api</i> autenticada con las credenciales del usuario.", s))
    story.append(sp(8))
    story.append(diag_arquitectura())
    story.append(caption("Figura 1 — Arquitectura de componentes del sistema.", s))

    # ── 4.2 Fases ────────────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(h1("4.2 Especificación de fases y ciclo de vida", s))
    story.append(hrule())
    story.append(body(
        "El proyecto sigue un ciclo de vida <b>iterativo incremental</b> organizado "
        "en tres fases principales. Cada incremento añade un nivel de funcionalidad "
        "probado de extremo a extremo antes de acometer el siguiente.", s))
    story.append(sp(8))

    story.append(h2("Fase 1 — Diseño", s))
    fases_d = [
        [Paragraph("<b>Actividad</b>", s["TH"]),
         Paragraph("<b>Descripción</b>", s["TH"]),
         Paragraph("<b>Entregable</b>", s["TH"])],
        ["Preparación del entorno", "Instalación de Python 3.14, Docker Desktop, "
         "Node.js, AWS CLI, extensión VS Code Alexa.", "Entorno operativo verificado"],
        ["Diseño de la arquitectura", "Decisión del stack (FastAPI + psycopg vs. "
         "asyncpg; pgvector vs. pg_trgm; Railway vs. ngrok). Documentado en §4-6 del "
         "DIARIO_TFG.md.", "Diagrama de componentes (Fig. 1)"],
        ["Diseño de interfaces", "Definición de los endpoints REST del servidor: "
         "/match, /match-text, /match-and-save-text, /health. "
         "Modelo de interacción de Alexa (intents, AMAZON.SearchQuery slot).",
         "Contrato JSON de la API"],
        ["Diseño de datos", "Modelo E/R: recipes, ingredients, recipe_ingredients, "
         "ingredient_edges. Forma Normal de Boyce-Codd (FNBC). "
         "schema.sql + migrate_001.sql.", "schema.sql validado"],
        ["Diseño de procedimientos", "Pipeline de ingesta 3 fases (discover → "
         "download → persist). Motor de matching con tiers y pg_trgm. "
         "Normalización determinista de ingredientes.", "ingest.py, match_engine.py, normalize.py"],
        ["Corrección de errores de diseño", "Revisión cruzada arquitectura↔requisitos. "
         "Detección del conflicto asyncpg/Python 3.14 y de la colisión de puertos 5432.",
         "Decisiones documentadas en §6 del DIARIO"],
        ["Diseño de casos de prueba", "Definición de batería de pruebas: unitarias "
         "(normalize), integración (match_engine + BD real) y sistema (Alexa end-to-end).",
         "Tabla de casos (ver §4.6)"],
    ]
    story.append(make_table(fases_d, [4*cm, 8.5*cm, 4*cm]))
    story.append(sp(10))

    story.append(h2("Fase 2 — Implementación", s))
    fases_i = [
        [Paragraph("<b>Actividad</b>", s["TH"]),
         Paragraph("<b>Descripción</b>", s["TH"])],
        ["Preparación del entorno de implementación",
         "Docker Compose con Postgres 17-alpine. Volumen nombrado postgres_data. "
         "Fichero .env (no versionado). Puerto 5433 para evitar colisión con Postgres nativo."],
        ["Desarrollo de la arquitectura",
         "Servidor FastAPI con lifespan (conexión psycopg única, caché de lemmas). "
         "Lambda Node.js con fetch nativo (Node 20.x). Túnel ngrok con subdominio fijo."],
        ["Desarrollo de interfaces",
         "POST /match-text: tokenización greedy n-gram, lemmatización, matching SQL "
         "por tiers. POST /match-and-save-text: ídem + login perezoso a Cookidoo "
         "y escritura en la colección configurada. GET /health."],
        ["Desarrollo de datos y procedimientos",
         "Script ingest.py: descubrir IDs (endpoint público sin login), "
         "descargar detalles (login + filtro language=='es'), persistir en lotes "
         "con SAVEPOINT. Flags --skip-existing y --batch-size. "
         "Resultado: 2639 recetas ES, 1652 ingredientes únicos, 30838 enlaces."],
        ["Corrección de errores de implementación",
         "Recetas en portugués mezcladas: filtro raw.language=='es' en la ingesta. "
         "asyncpg no compatible con Python 3.14: migrado a psycopg[binary] + "
         "WindowsSelectorEventLoopPolicy. Colisión Postgres 5432: puerto 5433."],
    ]
    story.append(make_table(fases_i, [5*cm, 11.5*cm]))
    story.append(sp(10))

    story.append(h2("Fase 3 — Pruebas", s))
    fases_p = [
        [Paragraph("<b>Actividad</b>", s["TH"]),
         Paragraph("<b>Descripción</b>", s["TH"])],
        ["Preparación del entorno de pruebas",
         "BD en estado conocido (backup pg_dump). ngrok activo. "
         "Lambda apuntando al subdominio fijo. Dispositivo Echo físico en la cuenta de desarrollo."],
        ["Ejecución de pruebas unitarias",
         "normalize.py: vectores de entrada/salida para compounds preservados, "
         "cuantificadores, modificadores. test_normalize.py con pytest."],
        ["Pruebas de integración (match_engine)",
         "Consultas con ingredientes exactos, variantes y derivados contra BD real. "
         "Verificación del score y matched_count. Umbral pg_trgm (0.38) validado."],
        ["Pruebas de sistema (end-to-end)",
         "Flujo completo voz → Alexa → Lambda → FastAPI → BD. "
         "Prueba del endpoint de guardado: receta visible en cookidoo.es/DIETA ANDRES. "
         "Latencias: /match-text ~165 ms, /match-and-save-text ~700 ms."],
        ["Reporte de errores y correcciones",
         "Errores registrados en DIARIO_TFG.md §6. Efectos derivados: "
         "ningún cambio en normalize.py afecta a match_engine sin re-canonicalizar la BD."],
    ]
    story.append(make_table(fases_p, [5*cm, 11.5*cm]))

    # ── 4.3 Actividades críticas ─────────────────────────────────────────────
    story.append(PageBreak())
    story.append(h1("4.3 Identificación de actividades críticas", s))
    story.append(hrule())
    story.append(body(
        "Se identifican las actividades con mayor potencial de bloqueo o retraso:", s))
    story.append(sp(6))

    crit = [
        [Paragraph("<b>Actividad</b>", s["TH"]),
         Paragraph("<b>Riesgo / problema encontrado</b>", s["TH"]),
         Paragraph("<b>Mitigación aplicada</b>", s["TH"]),
         Paragraph("<b>Nivel</b>", s["TH"])],
        ["Conexión async Python → Postgres",
         "asyncpg no tiene wheel para CPython 3.14; falla en runtime con "
         "ConnectionDoesNotExistError aunque TCP conecta.",
         "Migrado a psycopg[binary]==3.3.3 + WindowsSelectorEventLoopPolicy.",
         "ALTO"],
        ["Puerto Postgres 5432 ocupado",
         "Postgres nativo de Windows intercepta conexiones; auth falla con "
         "el usuario del proyecto.",
         "Mapeo 5433:5432 en Docker Compose y actualización de DATABASE_URL.",
         "ALTO"],
        ["Login Cookidoo y rate limiting",
         "El endpoint de autenticación de Cookidoo aplica rate limiting transitorio "
         "(HTTP 400) al cambiar de localización.",
         "Login perezoso con caché de sesión; reintento automático ante CookidooAuthException.",
         "MEDIO"],
        ["Filtrado de recetas no españolas",
         "El endpoint público cookidoo.es/search agrega mercado ibérico (ES+PT), "
         "~20% de recetas llegan en portugués.",
         "Filtro raw.language=='es' en la ingesta; oversample ×1.6 para compensar.",
         "MEDIO"],
        ["Estabilidad del túnel ngrok",
         "Sin subdominio reservado, cada reinicio de ngrok cambia la URL y la Lambda "
         "deja de funcionar.",
         "Cuenta ngrok con subdominio fijo underdone-snide-onstage.ngrok-free.dev.",
         "MEDIO"],
        ["Normalización de ingredientes (ASR)",
         "El ASR de Alexa introduce typos o variantes fonéticas que no coinciden "
         "con los lemmas del catálogo.",
         "Fallback pg_trgm con umbral 0.38; ontología ingredient_edges con 28 edges.",
         "MEDIO"],
    ]
    story.append(make_table(crit, [4.5*cm, 5.5*cm, 5*cm, 1.5*cm],
        style_extra=[
            ("BACKGROUND", (3,1), (3,2), HexColor("#fdecea")),
            ("BACKGROUND", (3,3), (3,6), HexColor("#fff8e1")),
        ]))

    # ── 4.4 Gestión de riesgos ───────────────────────────────────────────────
    story.append(sp(10))
    story.append(h1("4.4 Gestión de riesgos", s))
    story.append(hrule())
    story.append(body(
        "Los principales vectores de riesgo identificados en el proyecto son:", s))
    story.append(sp(6))

    story.append(h2("Seguridad y credenciales", s))
    for txt in [
        "Las credenciales <b>COOKIDOO_EMAIL</b> y <b>COOKIDOO_PASSWORD</b> se almacenan "
        "exclusivamente en <i>.env</i> (excluido de control de versiones mediante "
        "<i>.gitignore</i>). Nunca se persisten en la BD ni se transmiten al cliente.",
        "El servidor FastAPI se expone a internet únicamente a través del túnel ngrok, "
        "que añade HTTPS/TLS automático. No se abre ningún puerto adicional en el "
        "firewall del sistema.",
        "La Lambda de AWS utiliza un rol IAM de mínimo privilegio (solo "
        "<i>AWSLambdaBasicExecutionRole</i>); no tiene acceso directo a la BD.",
        "En el estado actual, las credenciales Cookidoo son de una sola cuenta "
        "(modelo mono-usuario). La evolución a multi-usuario requeriría OAuth Account "
        "Linking de Alexa y almacenamiento cifrado de refresh tokens.",
    ]:
        story.append(bullet(txt, s))
    story.append(sp(8))

    story.append(h2("Disponibilidad y continuidad", s))
    for txt in [
        "La BD PostgreSQL persiste en un volumen Docker nombrado (<i>postgres_data</i>). "
        "Un <i>docker compose down</i> sin <i>-v</i> no destruye los datos.",
        "El script de ingesta (<i>ingest.py</i>) es idempotente: puede reejecutarse "
        "sin duplicar filas gracias a upserts con <i>ON CONFLICT</i>.",
        "El túnel ngrok es un punto único de fallo en la fase de desarrollo. La "
        "migración prevista a AWS (RDS + Lambda con Mangum) elimina esta dependencia.",
        "Los tokens de Cookidoo caducan; el backend reintenta el login automáticamente "
        "ante <i>CookidooAuthException</i>.",
    ]:
        story.append(bullet(txt, s))
    story.append(sp(8))

    story.append(h2("Riesgos de disponibilidad externa", s))
    riesgos = [
        [Paragraph("<b>Riesgo</b>", s["TH"]),
         Paragraph("<b>Probabilidad</b>", s["TH"]),
         Paragraph("<b>Impacto</b>", s["TH"]),
         Paragraph("<b>Respuesta</b>", s["TH"])],
        ["API Cookidoo cambia endpoint",   "Baja",   "Alto",
         "Raw JSON almacenado en raw_json JSONB permite re-parsear sin re-ingestar."],
        ["Rate limiting Cookidoo",         "Media",  "Medio",
         "Semáforo de 5 peticiones concurrentes; backoff exponencial en la ingesta."],
        ["Cambio modelo ASR de Alexa",     "Baja",   "Medio",
         "Toda la tokenización vive en el backend (no en el modelo de Alexa)."],
        ["Rotura de ngrok en producción",  "Alta",   "Alto",
         "Migración planificada a endpoint permanente (AWS Lambda + Mangum)."],
    ]
    story.append(make_table(riesgos, [5*cm, 2.5*cm, 2*cm, 7*cm]))

    # ── 4.5 Recursos ────────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(h1("4.5 Recursos: tecnología, herramientas y recursos humanos", s))
    story.append(hrule())

    story.append(h2("Hardware", s))
    hw = [
        [Paragraph("<b>Recurso</b>", s["TH"]),
         Paragraph("<b>Especificación</b>", s["TH"]),
         Paragraph("<b>Uso en el proyecto</b>", s["TH"])],
        ["PC de desarrollo", "Windows 11 Home, Intel Core i7, 16 GB RAM, SSD NVMe",
         "Desarrollo, pruebas locales, ejecución de Docker y FastAPI."],
        ["Amazon Echo (dispositivo físico)", "Echo Dot 4.ª generación",
         "Pruebas de voz end-to-end en condiciones reales."],
        ["Servidor AWS (Lambda)", "Entorno serverless AWS eu-west-1",
         "Ejecución de la lógica de Alexa (Node.js 20.x)."],
    ]
    story.append(make_table(hw, [4*cm, 5.5*cm, 7*cm]))
    story.append(sp(8))

    story.append(h2("Software — Backend y base de datos", s))
    sw_be = [
        [Paragraph("<b>Herramienta / librería</b>", s["TH"]),
         Paragraph("<b>Versión</b>", s["TH"]),
         Paragraph("<b>Función</b>", s["TH"])],
        ["Python",                 "3.14",      "Lenguaje principal del backend."],
        ["FastAPI",                "0.115+",    "Framework REST asíncrono; endpoints /match*."],
        ["Uvicorn",                "0.34+",     "Servidor ASGI para FastAPI."],
        ["psycopg[binary]",        "3.3.3",     "Driver PostgreSQL async (reemplaza asyncpg)."],
        ["PostgreSQL",             "17-alpine", "BD relacional; pg_trgm para fuzzy matching."],
        ["Docker Desktop",         "4.x",       "Contenedor de Postgres en puerto 5433."],
        ["cookidoo-api",           "última",    "Autenticación y escritura en cuenta Cookidoo."],
        ["aiohttp",                "3.x",       "Cliente HTTP async para la ingesta de recetas."],
        ["python-dotenv",          "1.x",       "Carga de credenciales desde .env."],
        ["pydantic",               "2.x",       "Validación de modelos de request/response."],
    ]
    story.append(make_table(sw_be, [5.5*cm, 2*cm, 9*cm]))
    story.append(sp(8))

    story.append(h2("Software — Capa de voz e infraestructura", s))
    sw_voz = [
        [Paragraph("<b>Herramienta</b>", s["TH"]),
         Paragraph("<b>Versión</b>", s["TH"]),
         Paragraph("<b>Función</b>", s["TH"])],
        ["Alexa Skills Kit (ASK)", "SDK v2",    "Modelo de interacción y manejo de intents."],
        ["AWS Lambda",             "Node 20.x", "Ejecutor de la lógica de la skill (index.mjs)."],
        ["ngrok",                  "free tier", "Túnel HTTPS con subdominio fijo hacia FastAPI."],
        ["Node.js",                "20 LTS",    "Runtime de la Lambda; fetch nativo disponible."],
        ["Git / GitHub",           "2.x",       "Control de versiones del código fuente."],
        ["VS Code + Alexa ext.",   "—",         "IDE principal y pruebas del modelo de Alexa."],
    ]
    story.append(make_table(sw_voz, [5.5*cm, 2*cm, 9*cm]))
    story.append(sp(8))

    story.append(h2("Recursos humanos", s))
    story.append(body(
        "El proyecto es desarrollado íntegramente por <b>Andrés Carrero Fraile</b> "
        "(alumno), con la supervisión del tutor académico. Las responsabilidades "
        "incluyen análisis de requisitos, diseño de arquitectura, implementación, "
        "pruebas y documentación.", s))

    # ── 4.6 Evaluación ──────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(h1("4.6 Concreción y planificación de la evaluación", s))
    story.append(hrule())

    story.append(h2("Pruebas de aceptación — ERS", s))
    story.append(body(
        "Los criterios de aceptación se derivan de los requisitos funcionales "
        "establecidos en el ERS. La evaluación tiene dos participantes: el "
        "<b>autor/desarrollador</b> (pruebas técnicas) y el <b>tutor académico</b> "
        "(validación funcional y de completitud).", s))
    story.append(sp(8))

    story.append(h2("Tabla de casos de prueba", s))
    cp = [
        [Paragraph("<b>ID</b>", s["TH"]),
         Paragraph("<b>Descripción</b>", s["TH"]),
         Paragraph("<b>Entrada</b>", s["TH"]),
         Paragraph("<b>Resultado esperado</b>", s["TH"]),
         Paragraph("<b>Resultado obtenido</b>", s["TH"]),
         Paragraph("<b>¿OK?</b>", s["TH"])],
        ["CP-01", "Consulta básica por voz",
         "Voz: 'tengo pollo y arroz'",
         "≥1 receta con score>0, matched_count≥1",
         "3 recetas devueltas, score max 2.0", "✔"],
        ["CP-02", "Ingrediente con variante (cebolleta→cebolla)",
         "texto: 'cebolleta'",
         "Recetas con cebolla coinciden con w=0.6",
         "Tier 2 activado, score 0.6", "✔"],
        ["CP-03", "Ingrediente derivado (caldo de pollo→pollo)",
         "texto: 'pollo'",
         "Recetas con caldo de pollo puntúan w=0.3",
         "Tier 3 activado, score 0.3", "✔"],
        ["CP-04", "Typo/ASR (aaroz en lugar de arroz)",
         "texto: 'aaroz'",
         "pg_trgm cubre el typo, similitud>0.38",
         "Fallback activo, arroz resuelto", "✔"],
        ["CP-05", "Guardado de receta en Cookidoo",
         "POST /match-and-save-text {text:'pollo y arroz'}",
         "saved.collection_name='DIETA ANDRES', receta visible en web",
         "Receta añadida, response saved.recipe_id", "✔"],
        ["CP-06", "Sin ingredientes reconocidos",
         "texto: 'xyzabc'",
         "results=[], not_found=['xyzabc']",
         "Respuesta vacía, no error 500", "✔"],
        ["CP-07", "Latencia /match-text",
         "10 peticiones secuenciales",
         "p95 < 500 ms",
         "p95 ≈ 165 ms", "✔"],
        ["CP-08", "Latencia /match-and-save-text",
         "Primera llamada (login frío) y sucesivas",
         "Primera < 3 s; siguientes < 1 s",
         "Primera ≈ 2 s; siguientes ≈ 700 ms", "✔"],
        ["CP-09", "Idempotencia de la ingesta",
         "ingest.py ejecutado 2 veces seguidas",
         "COUNT(recipes) idéntico, 0 duplicados",
         "Upsert ON CONFLICT idempotente", "✔"],
        ["CP-10", "Integridad referencial BD",
         "SELECT COUNT(*) FROM recipe_ingredients ri "
         "LEFT JOIN recipes r ON r.id=ri.recipe_id WHERE r.id IS NULL",
         "0 huérfanos",
         "0 huérfanos", "✔"],
    ]
    story.append(make_table(cp, [1.2*cm, 3.2*cm, 3.2*cm, 3.5*cm, 3.5*cm, 1*cm]))
    story.append(sp(8))

    story.append(h2("Indicadores de calidad", s))
    story.append(body(
        "Se definen los siguientes indicadores cuantificables para verificar la "
        "aceptación del sistema:", s))
    kpis = [
        [Paragraph("<b>Indicador</b>", s["TH"]),
         Paragraph("<b>Objetivo</b>", s["TH"]),
         Paragraph("<b>Valor alcanzado</b>", s["TH"])],
        ["Latencia p95 /match-text",              "< 500 ms",   "~165 ms"],
        ["Latencia primera llamada con guardado",  "< 3 s",      "~2 s"],
        ["Cobertura de ingredientes en catálogo",  "> 1 500",    "1 652"],
        ["Recetas en español en BD",               "> 2 000",    "2 639"],
        ["Huérfanos en recipe_ingredients",        "= 0",        "0"],
        ["Casos de prueba superados",              "10 / 10",    "10 / 10"],
    ]
    story.append(make_table(kpis, [7*cm, 3*cm, 3*cm]))

    # ── 4.7 Documentación ───────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(h1("4.7 Definición y diseño de la documentación", s))
    story.append(hrule())

    docs = [
        [Paragraph("<b>Documento</b>", s["TH"]),
         Paragraph("<b>Contenido</b>", s["TH"]),
         Paragraph("<b>Audiencia</b>", s["TH"])],
        ["DIARIO_TFG.md", "Bitácora técnica completa: decisiones, problemas y soluciones.", "Autor / tutor"],
        ["encender.md", "Guía paso a paso para arrancar el sistema en una sesión nueva.", "Autor"],
        ["migracion.md", "Plan de migración a AWS (RDS, Lambda con Mangum, Secrets Manager).", "Tutor / tribunal"],
        ["Documentacion_TFG_Thermomix.pdf", "Versión presentable de la memoria técnica.", "Tribunal"],
        ["Sección 4 — Diseño del Proyecto (este doc.)", "Estructura tecnológica, diagramas, pruebas.", "Tribunal"],
        [".env.example", "Plantilla de variables de entorno (sin valores reales).", "Cualquier colaborador"],
    ]
    story.append(make_table(docs, [5.5*cm, 7.5*cm, 3.5*cm]))
    story.append(sp(10))

    # ── 4.7.a Estructura y diagrama de componentes ───────────────────────────
    story.append(h2("a) Estructura de la aplicación y diagrama de componentes", s))
    story.append(body(
        "El sistema se divide en cinco componentes principales que se comunican "
        "de forma secuencial:", s))
    comps = [
        ("Alexa Skill",      "Interfaz de voz. Modelo de interacción con dos intents: "
                              "BuscarRecetaIntent y GuardarRecetaIntent. "
                              "Usa AMAZON.SearchQuery para capturar la frase libre."),
        ("AWS Lambda",        "Lógica de orquestación en Node.js 20. Transforma la "
                              "respuesta de Alexa en una petición HTTP al backend y "
                              "formatea la respuesta de vuelta para Alexa."),
        ("ngrok",             "Túnel HTTPS que expone el servidor local a internet. "
                              "Subdominio fijo. Solo presente en la fase de desarrollo."),
        ("FastAPI (Python)",  "Motor de matching: tokenización greedy n-gram, "
                              "lemmatización, consulta SQL por tiers. Gestión de "
                              "sesión Cookidoo para escritura."),
        ("PostgreSQL 17",     "Catálogo de 2639 recetas y 1652 ingredientes. "
                              "Extensión pg_trgm para búsqueda fuzzy. "
                              "Contenerizado en Docker en el puerto 5433."),
    ]
    for name, desc in comps:
        story.append(bullet(f"<b>{name}</b>: {desc}", s))
    story.append(sp(8))

    # ── 4.7.b Diagrama de componentes (ya hay Fig 1, añadimos referencia) ────
    story.append(h2("b) Diagrama de componentes", s))
    story.append(body("Ver Figura 1 (página 1). A continuación se muestra el "
                      "diagrama de despliegue complementario:", s))
    story.append(sp(4))
    story.append(diag_despliegue())
    story.append(caption("Figura 2 — Diagrama de despliegue (notación UML simplificada).", s))

    # ── 4.7.c Diseño de interfaces ───────────────────────────────────────────
    story.append(sp(6))
    story.append(h2("c) Diseño de interfaces", s))
    story.append(h3("API REST del servidor FastAPI", s))
    endpoints = [
        [Paragraph("<b>Endpoint</b>", s["TH"]),
         Paragraph("<b>Método</b>", s["TH"]),
         Paragraph("<b>Body / parámetros</b>", s["TH"]),
         Paragraph("<b>Respuesta</b>", s["TH"])],
        ["/match",               "POST",
         '{"ingredients": ["str",...], "limit": N}',
         'JSON: {results:[{recipe_id, name, score, matched_count}]}'],
        ["/match-text",          "POST",
         '{"text": "frase libre", "limit": N}',
         'JSON: {query:{matched:[],not_found:[]}, results:[...]}'],
        ["/match-and-save-text", "POST",
         '{"text": "frase libre", "limit": N}',
         'JSON: {query:..., results:[...], saved:{recipe_id, collection_name,...}}'],
        ["/health",              "GET",  "—",
         '{"ok": true}'],
    ]
    story.append(make_table(endpoints, [4*cm, 1.5*cm, 5.5*cm, 5.5*cm]))
    story.append(sp(6))

    story.append(h3("Modelo de interacción Alexa", s))
    alexa_model = [
        [Paragraph("<b>Intent</b>", s["TH"]),
         Paragraph("<b>Slot</b>", s["TH"]),
         Paragraph("<b>Ejemplos de utterance</b>", s["TH"])],
        ["BuscarRecetaIntent",  "query (AMAZON.SearchQuery)",
         '"tengo {query}", "busca recetas con {query}", "hay algo con {query}"'],
        ["GuardarRecetaIntent", "query (AMAZON.SearchQuery)",
         '"guarda una receta con {query}", "añade algo con {query} a mi lista"'],
        ["AMAZON.HelpIntent",   "—", '"ayuda", "qué puedo decir"'],
        ["AMAZON.StopIntent",   "—", '"para", "cancela", "adiós"'],
    ]
    story.append(make_table(alexa_model, [4.5*cm, 4*cm, 8*cm]))

    # ── 4.7.d Base de datos ──────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(h2("d) Diseño de la Base de datos — E/R y modelo relacional (FNBC)", s))

    story.append(h3("Diagrama Entidad-Relación", s))
    story.append(diag_er())
    story.append(caption("Figura 3 — Diagrama E/R simplificado del catálogo de recetas.", s))
    story.append(sp(8))

    story.append(h3("Modelo relacional en FNBC", s))
    story.append(body(
        "Todas las tablas están en <b>Forma Normal de Boyce-Codd (FNBC)</b>: "
        "cada determinante funcional es una superclave de la tabla correspondiente.", s))

    fnbc_tables = [
        ("recipes",
         "id TEXT PK | name, total_time, active_time, difficulty, "
         "serving_size, image_url, thumbnail_url, url, raw_json JSONB, fetched_at",
         "id → todos los demás atributos. Una receta tiene un único ID."),
        ("ingredients",
         "id SERIAL PK | lemma_canonical TEXT UNIQUE, name_display, name_normalized",
         "id → lemma_canonical → (name_display, name_normalized). "
         "lemma_canonical también es superclave (UNIQUE)."),
        ("recipe_ingredients",
         "(recipe_id, ingredient_id) PK | description",
         "(recipe_id, ingredient_id) → description. "
         "Clave compuesta es la única superclave."),
        ("ingredient_edges",
         "(child_lemma, parent_lemma, relation) PK",
         "La clave compuesta es la única superclave. "
         "Sin dependencias parciales ni transitivas."),
    ]
    fnbc_data = [
        [Paragraph("<b>Tabla</b>", s["TH"]),
         Paragraph("<b>Atributos</b>", s["TH"]),
         Paragraph("<b>Dependencias funcionales (FNBC)</b>", s["TH"])]
    ]
    for name, attrs, deps in fnbc_tables:
        fnbc_data.append([name, Paragraph(attrs, s["TD"]), Paragraph(deps, s["TD"])])
    story.append(make_table(fnbc_data, [3.5*cm, 7*cm, 6*cm]))

    # ── 4.7.e Diagrama de despliegue ─────────────────────────────────────────
    story.append(sp(8))
    story.append(h2("e) Diagrama de despliegue", s))
    story.append(body("Ver Figura 2 (sección b anterior). El diagrama muestra los "
                      "nodos físicos y los artefactos desplegados en cada uno.", s))

    # ── 4.7.f Casos de uso ───────────────────────────────────────────────────
    story.append(sp(6))
    story.append(h2("f) Diagramas de casos de uso", s))
    story.append(diag_caso_uso_consultar())
    story.append(caption("Figura 4 — Casos de uso principales del sistema.", s))
    story.append(sp(6))

    cu_table = [
        [Paragraph("<b>CU</b>", s["TH"]),
         Paragraph("<b>Nombre</b>", s["TH"]),
         Paragraph("<b>Actor principal</b>", s["TH"]),
         Paragraph("<b>Precondición</b>", s["TH"]),
         Paragraph("<b>Postcondición</b>", s["TH"])],
        ["CU-01", "Consultar recetas por ingredientes",
         "Usuario",
         "Skill activa; BD con ≥1 receta.",
         "Se devuelven ≤N recetas ordenadas por score."],
        ["CU-02", "Guardar receta en Cookidoo",
         "Usuario / Cookidoo API",
         "CU-01 exitoso; sesión Cookidoo activa.",
         "Receta visible en la colección DIETA ANDRES."],
        ["CU-03", "Ingestar catálogo de recetas",
         "Administrador (script)",
         "Credenciales Cookidoo y BD operativas.",
         "Nuevas recetas ES persistidas; 0 duplicados."],
    ]
    story.append(make_table(cu_table, [1.2*cm, 4*cm, 2.8*cm, 4*cm, 4.5*cm]))

    # ── 4.7.g Pruebas ────────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(h2("g) Pruebas — Casos, evaluación, corrección y efectos derivados", s))
    story.append(body(
        "La estrategia de pruebas sigue una pirámide de tres niveles. "
        "Los casos de prueba detallados (CP-01 a CP-10) se recogen en la "
        "sección 4.6. A continuación se documentan los procedimientos de "
        "corrección y los efectos derivados observados.", s))
    story.append(sp(6))

    story.append(h3("Pruebas unitarias", s))
    story.append(body(
        "<b>Módulo normalize.py:</b> se ejecuta con <i>pytest</i> cubriendo "
        "los casos de compounds preservados (e.g., 'aceite de oliva virgen extra'), "
        "cuantificadores eliminados ('200 g de harina' → 'harina') y modificadores "
        "ignorados ('sal gruesa' → 'sal'). Cualquier cambio en la función "
        "<i>canonicalize()</i> requiere re-canonicalizar la BD mediante "
        "<i>recanonicalize.py</i> para mantener la consistencia.", s))
    story.append(sp(4))

    story.append(h3("Pruebas de integración", s))
    story.append(body(
        "<b>match_engine.py contra BD real:</b> se comprueba que el SQL de tiers "
        "devuelve los scores correctos (1.0 exacto, 0.6 variante, 0.3 derivado) "
        "y que el fallback pg_trgm se activa exclusivamente cuando el lemma no "
        "está en el índice. Se usa una BD de prueba restaurada desde backup para "
        "garantizar un estado conocido.", s))
    story.append(sp(4))

    story.append(h3("Pruebas de sistema (end-to-end)", s))
    story.append(body(
        "Pipeline completo: voz → Alexa → Lambda → ngrok → FastAPI → BD. "
        "Se usan el simulador de voz del Alexa Developer Console y un dispositivo "
        "Echo físico. Los logs de uvicorn muestran en tiempo real los lemmas "
        "reconocidos y las recetas devueltas, lo que permite verificar el "
        "comportamiento sin instrumentar el código.", s))
    story.append(sp(4))

    story.append(h3("Pruebas de integración con Cookidoo", s))
    story.append(body(
        "El script <i>test_cookidoo_add.py</i> verifica la integración de "
        "escritura de forma aislada (sin pasar por el servidor). Comprueba login, "
        "selección de colección por nombre y adición de receta por ID. "
        "Se ejecuta con credenciales reales antes de desplegar cambios en el "
        "endpoint <i>/match-and-save-text</i>.", s))
    story.append(sp(8))

    story.append(h3("Corrección de errores y efectos derivados", s))
    errores = [
        [Paragraph("<b>Error detectado</b>", s["TH"]),
         Paragraph("<b>Corrección aplicada</b>", s["TH"]),
         Paragraph("<b>Efectos derivados</b>", s["TH"])],
        ["asyncpg no funciona en Python 3.14",
         "Migración a psycopg[binary] + WindowsSelectorEventLoopPolicy.",
         "requirements.txt actualizado; advertencia DeprecationWarning en 3.14 "
         "(no crítica; desaparece al migrar a Linux)."],
        ["Puerto 5432 ocupado por Postgres nativo",
         "Cambio a 5433 en docker-compose.yml y DATABASE_URL.",
         "Cualquier herramienta de BD (DBeaver, psql) debe conectar al 5433."],
        ["Recetas en portugués (~20%)",
         "Filtro raw.language=='es' en ingest.py; oversample ×1.6.",
         "Tiempo de ingesta ligeramente mayor (más IDs descubiertos antes de "
         "llegar al target)."],
        ["Caducidad de tokens Cookidoo",
         "Login perezoso con reintento automático ante CookidooAuthException.",
         "Primera petición tras caducidad tarda ~2 s extra."],
    ]
    story.append(make_table(errores, [4.5*cm, 5.5*cm, 6.5*cm]))

    # ── 4.7.h Herramientas SW y HW ───────────────────────────────────────────
    story.append(PageBreak())
    story.append(h2("h) Descripción de herramientas Software y Hardware", s))
    story.append(body(
        "A continuación se detallan todas las herramientas empleadas durante "
        "el desarrollo, con justificación de su elección:", s))
    story.append(sp(6))

    tools_data = [
        [Paragraph("<b>Herramienta</b>", s["TH"]),
         Paragraph("<b>Categoría</b>", s["TH"]),
         Paragraph("<b>Justificación de uso</b>", s["TH"])],
        ["Python 3.14 / CPython", "Lenguaje",
         "Soporte nativo de asyncio; ecosistema de librerías para IA/datos. "
         "Versión 3.14 disponible en el equipo de desarrollo."],
        ["FastAPI 0.115+", "Framework web",
         "API async con tipado estático, generación automática de OpenAPI "
         "y validación de modelos vía Pydantic. Ideal para endpoints de baja latencia."],
        ["Uvicorn", "Servidor ASGI",
         "Único servidor ASGI de referencia para FastAPI. "
         "Arranque rápido; recarga automática en desarrollo."],
        ["psycopg[binary] 3.3.3", "Driver DB",
         "Único driver PostgreSQL async compatible con CPython 3.14 en Windows "
         "(asyncpg rompe en runtime). Wheel precompilado disponible."],
        ["PostgreSQL 17-alpine", "Base de datos",
         "SGBD relacional robusto con extensión pg_trgm (fuzzy matching) "
         "y soporte JSONB nativo. Imagen Alpine para contenedor compacto."],
        ["Docker Desktop 4.x", "Contenedor",
         "Aísla Postgres del entorno Windows. Evita conflictos con el "
         "Postgres nativo del sistema. Volumen persistente entre reinicios."],
        ["cookidoo-api", "Integración",
         "Librería no oficial para autenticación y gestión de colecciones "
         "en Cookidoo. Uso directo de los headers de sesión para peticiones HTTP raw."],
        ["ngrok (free)", "Túnel",
         "Expone el servidor local por HTTPS con subdominio reservado fijo. "
         "Sin coste en fase de desarrollo; latencia añadida < 30 ms."],
        ["AWS Lambda (Node.js 20)", "Serverless",
         "Integración nativa con Alexa Skills Kit. "
         "fetch nativo desde Node 18. Sin coste a escala de prototipo."],
        ["Alexa Skills Kit (ASK)", "Plataforma voz",
         "Marco oficial de Amazon para skills de Alexa. AMAZON.SearchQuery "
         "permite frases libres sin slot vocabulary preconfigurado."],
        ["Node.js 20 LTS", "Runtime Lambda",
         "Versión LTS con fetch global nativo. Necesario para el código "
         "de la Lambda (no usa axios ni node-fetch)."],
        ["Git + GitHub", "VCS",
         "Control de versiones distribuido. .gitignore excluye .env para "
         "evitar filtración de credenciales."],
        ["VS Code + extensión Alexa", "IDE",
         "Depuración del servidor Python y edición del modelo de interacción "
         "de Alexa desde el mismo entorno."],
        ["aiohttp", "HTTP client",
         "Cliente HTTP async para la ingesta: peticiones paralelas (semáforo=5) "
         "al endpoint público de Cookidoo sin login."],
        ["Amazon Echo Dot 4ª gen.", "HW periférico",
         "Pruebas de voz en condiciones reales. Registrado en la misma cuenta "
         "Amazon del Developer Console."],
    ]
    story.append(make_table(tools_data, [4*cm, 2.5*cm, 10*cm]))

    # ── Cierre ───────────────────────────────────────────────────────────────
    story.append(sp(20))
    story.append(hrule(C_ACCENT, 2))
    story.append(body(
        f"<i>Documento generado automáticamente el "
        f"{datetime.date.today().strftime('%d/%m/%Y')} · "
        f"TFG Thermomix-Alexa · Andrés Carrero Fraile</i>", s))

    return story


# ════════════════════════════════════════════════════════════════════════════
# Cabecera y pie de página
# ════════════════════════════════════════════════════════════════════════════
def on_page(canvas, doc):
    canvas.saveState()
    W_p, H_p = A4
    # Cabecera
    canvas.setFillColor(C_PRIMARY)
    canvas.rect(0, H_p - 1.8*cm, W_p, 1.8*cm, fill=1, stroke=0)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.setFillColor(white)
    canvas.drawString(2.5*cm, H_p - 1.1*cm, "TFG — Thermomix Alexa Cookidoo")
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(W_p - 2.5*cm, H_p - 1.1*cm,
                           "4. Diseño del Proyecto — Estructura Tecnológica")
    # Pie
    canvas.setFillColor(C_PRIMARY)
    canvas.rect(0, 0, W_p, 1.2*cm, fill=1, stroke=0)
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(white)
    canvas.drawString(2.5*cm, 0.45*cm, "Andrés Carrero Fraile · 2026")
    canvas.drawRightString(W_p - 2.5*cm, 0.45*cm,
                           f"Pág. {doc.page}")
    canvas.restoreState()


# ════════════════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    out = r"D:\TRABAJO_FIN_GRADO_THERMOMIX\Seccion4_Diseno_Proyecto.pdf"
    s = make_styles()
    doc = make_doc(out)
    story = build_story(s)
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"PDF generado: {out}")
