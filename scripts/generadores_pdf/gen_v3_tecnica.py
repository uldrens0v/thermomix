# -*- coding: utf-8 -*-
"""
gen_v3_tecnica.py
Genera Seccion4_V3_Tecnica.pdf — estilo TECNICO MINIMALISTA (V3).
Pipeline: Alexa Skill -> AWS Lambda -> ngrok -> FastAPI -> PostgreSQL
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether, Flowable
)
from reportlab.graphics.shapes import (
    Drawing, Rect, String, Line, Polygon, Group, Circle
)
from reportlab.graphics import renderPDF
from reportlab.pdfgen import canvas as pdfcanvas
import datetime

# ─── PALETA V3 ───────────────────────────────────────────────────────────────
C_SLATE   = HexColor("#37474f")   # primario gris pizarra
C_BLUE    = HexColor("#0288d1")   # acento azul electrico
C_GREEN   = HexColor("#69f0ae")   # exito / PASS
C_RED     = HexColor("#ef5350")   # error / FAIL
C_BG      = white                 # fondo blanco puro
C_LIGHT   = HexColor("#f5f5f5")   # gris muy claro
C_BORDER  = HexColor("#b0bec5")   # borde tabla fino
C_DARK    = HexColor("#212121")   # texto muy oscuro
C_MID     = HexColor("#546e7a")   # gris medio

W, H = A4  # 595.27 x 841.89 pts
PAGE_W = W - 5*cm   # ancho util

# ─── ESTILOS ─────────────────────────────────────────────────────────────────
def make_styles():
    ss = getSampleStyleSheet()

    def add(name, **kw):
        kw.setdefault("fontName", "Helvetica")
        kw.setdefault("fontSize", 10)
        kw.setdefault("textColor", C_SLATE)
        kw.setdefault("leading", 14)
        kw.setdefault("spaceAfter", 4)
        if name not in ss:
            ss.add(ParagraphStyle(name=name, **kw))
        return ss[name]

    # H1: numero grande azul + texto pizarra
    add("V3H1",
        fontName="Helvetica-Bold", fontSize=18,
        textColor=C_SLATE, leading=22,
        spaceBefore=18, spaceAfter=6)

    # H2: prefijo ">" azul
    add("V3H2",
        fontName="Helvetica-Bold", fontSize=12,
        textColor=C_SLATE, leading=16,
        spaceBefore=14, spaceAfter=4)

    # H3: mayusculas pequeñas monoespaciado
    add("V3H3",
        fontName="Courier-Bold", fontSize=9,
        textColor=C_MID, leading=13,
        spaceBefore=10, spaceAfter=3)

    # Cuerpo normal
    add("V3Body",
        fontName="Helvetica", fontSize=10,
        textColor=C_SLATE, leading=14,
        spaceAfter=6)

    # Cuerpo justificado
    add("V3BodyJ",
        fontName="Helvetica", fontSize=10,
        textColor=C_SLATE, leading=14,
        spaceAfter=6, alignment=TA_JUSTIFY)

    # Bullet: guion en azul
    add("V3Bullet",
        fontName="Helvetica", fontSize=10,
        textColor=C_SLATE, leading=14,
        leftIndent=16, spaceAfter=3,
        bulletIndent=0)

    # Codigo Courier
    add("V3Code",
        fontName="Courier", fontSize=8.5,
        textColor=C_SLATE, leading=12,
        spaceAfter=2)

    # Caption figura
    add("V3Caption",
        fontName="Helvetica-Oblique", fontSize=8,
        textColor=C_MID, leading=11,
        alignment=TA_CENTER, spaceAfter=10)

    # Pie de tabla cabecera
    add("V3ThCell",
        fontName="Helvetica-Bold", fontSize=8.5,
        textColor=C_SLATE, leading=11)

    # Celda tabla normal
    add("V3TdCell",
        fontName="Helvetica", fontSize=8.5,
        textColor=C_SLATE, leading=11)

    # Celda codigo tabla
    add("V3TdCode",
        fontName="Courier", fontSize=8,
        textColor=C_SLATE, leading=11)

    # PASS / FAIL
    add("V3Pass",
        fontName="Helvetica-Bold", fontSize=9,
        textColor=HexColor("#1b5e20"), leading=11)
    add("V3Fail",
        fontName="Helvetica-Bold", fontSize=9,
        textColor=C_RED, leading=11)

    return ss

STYLES = make_styles()

# ─── HELPERS FLOWABLE ────────────────────────────────────────────────────────
def h1(num, text):
    """Titulo H1 con numero en azul y linea azul debajo."""
    label = f'<font color="#0288d1" size="20"><b>{num}</b></font>  <font color="#37474f"><b>{text}</b></font>'
    return [
        Paragraph(label, STYLES["V3H1"]),
        HRFlowable(width="100%", thickness=1.5, color=C_BLUE, spaceAfter=8),
    ]

def h2(text):
    label = f'<font color="#0288d1">&#x203A;</font>  <b>{text}</b>'
    return Paragraph(label, STYLES["V3H2"])

def h3(text):
    return Paragraph(text.upper(), STYLES["V3H3"])

def body(text):
    return Paragraph(text, STYLES["V3Body"])

def bodyj(text):
    return Paragraph(text, STYLES["V3BodyJ"])

def bullet(text):
    return Paragraph(f'<font color="#0288d1">&#x2013;</font>  {text}', STYLES["V3Bullet"])

def caption(text):
    return Paragraph(text, STYLES["V3Caption"])

def sp(h=6):
    return Spacer(1, h)

def code_block(lines):
    """Bloque de codigo en tabla 1-celda con fondo gris."""
    text = "<br/>".join(lines)
    cell = Paragraph(f'<font face="Courier" size="8">{text}</font>', STYLES["V3Code"])
    t = Table([[cell]], colWidths=[PAGE_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), C_LIGHT),
        ("BOX", (0,0), (-1,-1), 0.5, C_BORDER),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    return t

def mini_table(headers, rows, col_widths=None):
    """Tabla ultra minimalista: solo lineas horizontales."""
    if col_widths is None:
        col_widths = [PAGE_W / len(headers)] * len(headers)
    header_cells = [Paragraph(h.upper(), STYLES["V3ThCell"]) for h in headers]
    data = [header_cells]
    for row in rows:
        data.append([Paragraph(str(c), STYLES["V3TdCell"]) for c in row])
    t = Table(data, colWidths=col_widths)
    style = [
        # Sin relleno en cabecera (minimalista)
        ("BACKGROUND", (0,0), (-1,0), white),
        # Linea gruesa azul bajo cabecera
        ("LINEBELOW", (0,0), (-1,0), 1.5, C_BLUE),
        # Lineas horizontales finas entre filas
        ("LINEBELOW", (0,1), (-1,-1), 0.3, C_BORDER),
        # Sin padding lateral extremo, minimo vertical
        ("LEFTPADDING", (0,0), (-1,-1), 2),
        ("RIGHTPADDING", (0,0), (-1,-1), 2),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]
    t.setStyle(TableStyle(style))
    return t

def pass_fail(value, threshold_ok):
    """Retorna Paragraph PASS o FAIL segun condicion."""
    if threshold_ok:
        return Paragraph('<font color="#1b5e20"><b>PASS</b></font>', STYLES["V3Pass"])
    else:
        return Paragraph('<font color="#ef5350"><b>FAIL</b></font>', STYLES["V3Fail"])

# ─── CABECERA / PIE DE PAGINA ─────────────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()
    page_num = doc.page
    # Cabecera: linea azul 2pt + texto monoespaciado
    canvas.setStrokeColor(C_BLUE)
    canvas.setLineWidth(2)
    canvas.line(2.5*cm, H - 2.0*cm, W - 2.5*cm, H - 2.0*cm)
    canvas.setFont("Courier", 7)
    canvas.setFillColor(C_SLATE)
    canvas.drawString(2.5*cm, H - 1.7*cm, "TFG // Asistente Conversacional Thermomix-Alexa // Sección 4 — Diseño del Proyecto")
    canvas.setFillColor(C_BLUE)
    canvas.drawRightString(W - 2.5*cm, H - 1.7*cm, f"p.{page_num}")
    # Pie: linea gris 0.5pt + texto muy pequeño
    canvas.setStrokeColor(C_BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(2.5*cm, 1.8*cm, W - 2.5*cm, 1.8*cm)
    canvas.setFont("Helvetica", 6.5)
    canvas.setFillColor(C_MID)
    canvas.drawString(2.5*cm, 1.3*cm, "Andrés Carrero Fraile · Universidad · 2025-2026")
    canvas.drawRightString(W - 2.5*cm, 1.3*cm, "Confidencial — uso académico")
    canvas.restoreState()

# ─── FIGURA 1: ARQUITECTURA (GRAFO DE DEPENDENCIAS) ──────────────────────────
def fig_arquitectura():
    dw, dh = PAGE_W, 200
    d = Drawing(dw, dh)

    # Nodos: (label, x, y, w, h)
    nodes = [
        ("Alexa\n(Usuario)", 20, 80, 80, 40),
        ("AWS Lambda\n(Node.js)", 130, 80, 90, 40),
        ("ngrok\ntunnel", 250, 80, 80, 40),
        ("FastAPI\n(Python)", 360, 80, 80, 40),
        ("PostgreSQL\n:5433", 470, 80, 90, 40),
    ]

    def draw_node(label, x, y, w, h):
        d.add(Rect(x, y, w, h, fillColor=white, strokeColor=C_SLATE, strokeWidth=0.8))
        lines = label.split("\n")
        for i, line in enumerate(lines):
            cy = y + h/2 + (len(lines)-1)*6 - i*12
            d.add(String(x + w/2, cy - 3, line,
                         fontName="Courier", fontSize=7,
                         fillColor=C_SLATE, textAnchor="middle"))

    for (label, x, y, w, h) in nodes:
        draw_node(label, x, y, w, h)

    # Flechas entre nodos
    arrow_pairs = [
        (0, 1, "HTTPS/JSON"),
        (1, 2, "HTTP POST"),
        (2, 3, "HTTP forward"),
        (3, 4, "psycopg3\nasync"),
    ]
    for (a_idx, b_idx, lbl) in arrow_pairs:
        ax = nodes[a_idx][1] + nodes[a_idx][3]
        ay = nodes[a_idx][2] + nodes[a_idx][4]/2
        bx = nodes[b_idx][1]
        by = nodes[b_idx][2] + nodes[b_idx][4]/2
        # Linea azul
        d.add(Line(ax, ay, bx - 5, by, strokeColor=C_BLUE, strokeWidth=0.8))
        # Punta triangular
        d.add(Polygon([bx-5, by+4, bx, by, bx-5, by-4],
                      fillColor=C_BLUE, strokeColor=C_BLUE, strokeWidth=0.5))
        # Etiqueta sobre la flecha
        mx = (ax + bx) / 2
        my = ay + 8
        lbl_lines = lbl.split("\n")
        for i, ll in enumerate(lbl_lines):
            d.add(String(mx, my - i*9, ll,
                         fontName="Courier", fontSize=6.5,
                         fillColor=C_MID, textAnchor="middle"))

    # Nota de protocolo en la parte superior
    d.add(String(dw/2, dh - 15,
                 "Fig. 1 — Arquitectura: Grafo de Dependencias del Pipeline",
                 fontName="Helvetica-Oblique", fontSize=8,
                 fillColor=C_MID, textAnchor="middle"))

    # Leyenda
    d.add(Rect(20, 10, 10, 8, fillColor=white, strokeColor=C_SLATE, strokeWidth=0.8))
    d.add(String(35, 12, "Componente", fontName="Courier", fontSize=6.5, fillColor=C_SLATE))
    d.add(Line(80, 14, 100, 14, strokeColor=C_BLUE, strokeWidth=0.8))
    d.add(String(105, 12, "Dependencia / protocolo", fontName="Courier", fontSize=6.5, fillColor=C_MID))

    return d

# ─── FIGURA 2: E/R ESTILO GRID TECNICO ───────────────────────────────────────
def fig_er():
    dw, dh = PAGE_W, 260
    d = Drawing(dw, dh)

    d.add(String(dw/2, dh - 12,
                 "Fig. 2 — Modelo Entidad-Relación (estilo grid técnico)",
                 fontName="Helvetica-Oblique", fontSize=8,
                 fillColor=C_MID, textAnchor="middle"))

    # Entidades: (nombre, x, y, atributos)
    entities = [
        ("recipes", 20, 120,
         ["id: TEXT PK", "name: TEXT", "total_time: INT", "raw_json: JSONB", "fetched_at: TIMESTAMPTZ"]),
        ("ingredients", 200, 120,
         ["id: SERIAL PK", "lemma_canonical: TEXT UNIQUE", "name_display: TEXT"]),
        ("recipe_ingredients", 100, 20,
         ["recipe_id: TEXT FK", "ingredient_id: INT FK", "description: TEXT", "(PK compuesta)"]),
        ("ingredient_edges", 360, 120,
         ["child_lemma: TEXT", "parent_lemma: TEXT", "relation: TEXT", "(PK compuesta)"]),
    ]

    ew = 130
    for (name, ex, ey, attrs) in entities:
        row_h = 13
        total_h = (1 + len(attrs)) * row_h
        # Caja exterior
        d.add(Rect(ex, ey, ew, total_h, fillColor=white, strokeColor=C_SLATE, strokeWidth=0.8))
        # Cabecera nombre
        d.add(Rect(ex, ey + total_h - row_h, ew, row_h,
                   fillColor=C_LIGHT, strokeColor=C_SLATE, strokeWidth=0.5))
        d.add(String(ex + 4, ey + total_h - row_h + 3, name,
                     fontName="Courier-Bold", fontSize=7.5, fillColor=C_SLATE))
        # Atributos
        for i, attr in enumerate(attrs):
            ay = ey + total_h - (i+2)*row_h
            d.add(Line(ex, ay + row_h, ex + ew, ay + row_h,
                       strokeColor=C_BORDER, strokeWidth=0.3))
            d.add(String(ex + 4, ay + 3, attr,
                         fontName="Courier", fontSize=6.5, fillColor=C_MID))

    # Relaciones con notacion textual
    rels = [
        # (x1,y1, x2,y2, label)
        (85, 185, 100, 85, "1:N"),       # recipes -> recipe_ingredients (approx)
        (200, 145, 165, 85, "1:N"),      # ingredients -> recipe_ingredients
    ]
    for (x1, y1, x2, y2, lbl) in rels:
        d.add(Line(x1, y1, x2, y2, strokeColor=C_BLUE, strokeWidth=0.7))
        mx, my = (x1+x2)/2, (y1+y2)/2
        d.add(String(mx + 3, my, lbl,
                     fontName="Courier-Bold", fontSize=7, fillColor=C_BLUE))

    # Relacion ingredient_edges (auto-referencia implicita)
    d.add(Line(360+130/2, 185, 330, 185,
               strokeColor=C_BLUE, strokeWidth=0.7, strokeDashArray=[3,2]))
    d.add(String(335, 190, "self-ref\nlemma→lemma",
                 fontName="Courier", fontSize=6, fillColor=C_MID))

    return d

# ─── FIGURA 3: DESPLIEGUE COMO TABLA DE INFRAESTRUCTURA ──────────────────────
def fig_despliegue():
    dw, dh = PAGE_W, 50
    d = Drawing(dw, dh)
    # Solo un pequeno diagrama de red simplificado encima de la tabla
    # Nodos en linea: [User] --HTTPS--> [AWS] --HTTP--> [PC Local] --TCP--> [PG]
    nodes_d = [("User", 10), ("AWS\nCloud", 130), ("PC\nLocal", 260), ("PG\n:5433", 390)]
    for (lbl, nx) in nodes_d:
        d.add(Rect(nx, 18, 55, 24, fillColor=white, strokeColor=C_SLATE, strokeWidth=0.8))
        for i, ln in enumerate(lbl.split("\n")):
            d.add(String(nx+27, 35 - i*11, ln,
                         fontName="Courier", fontSize=7, fillColor=C_SLATE, textAnchor="middle"))

    proto_labels = ["HTTPS", "HTTP+TLS\n(ngrok)", "psycopg3"]
    for i in range(3):
        ax = nodes_d[i][1] + 55
        bx = nodes_d[i+1][1]
        mid_y = 30
        d.add(Line(ax, mid_y, bx - 4, mid_y, strokeColor=C_BLUE, strokeWidth=0.7))
        d.add(Polygon([bx-4, mid_y+3, bx, mid_y, bx-4, mid_y-3],
                      fillColor=C_BLUE, strokeColor=C_BLUE))
        lns = proto_labels[i].split("\n")
        for j, ll in enumerate(lns):
            d.add(String((ax+bx)/2, mid_y + 5 + j*8, ll,
                         fontName="Courier", fontSize=6, fillColor=C_MID, textAnchor="middle"))

    d.add(String(dw/2, 8, "Fig. 3a — Diagrama de red simplificado",
                 fontName="Helvetica-Oblique", fontSize=7,
                 fillColor=C_MID, textAnchor="middle"))
    return d

# ─── FIGURA 4: DIAGRAMA DE SECUENCIA SIMPLIFICADO ────────────────────────────
def fig_secuencia():
    dw, dh = PAGE_W, 230
    d = Drawing(dw, dh)

    d.add(String(dw/2, dh - 12,
                 "Fig. 4 — Diagrama de secuencia: flujo voz → respuesta",
                 fontName="Helvetica-Oblique", fontSize=8,
                 fillColor=C_MID, textAnchor="middle"))

    # Actores / columnas verticales
    actors = ["Usuario\n(voz)", "Alexa\nSkill", "Lambda\n(Node)", "FastAPI\n(Python)", "PostgreSQL"]
    ax_positions = [40, 130, 230, 330, 450]
    top_y = dh - 40
    bottom_y = 20

    # Lineas de vida
    for i, (name, ax) in enumerate(zip(actors, ax_positions)):
        # Caja actor arriba
        d.add(Rect(ax - 30, top_y - 16, 60, 16,
                   fillColor=C_LIGHT, strokeColor=C_SLATE, strokeWidth=0.7))
        for j, ln in enumerate(name.split("\n")):
            d.add(String(ax, top_y - 5 - j*9, ln,
                         fontName="Courier", fontSize=6.5, fillColor=C_SLATE, textAnchor="middle"))
        # Linea vertical de vida (punteada)
        d.add(Line(ax, top_y - 16, ax, bottom_y,
                   strokeColor=C_BORDER, strokeWidth=0.5, strokeDashArray=[4,3]))

    # Mensajes horizontales (y, from_idx, to_idx, label, return=False)
    msgs = [
        (top_y - 30, 0, 1, "\"que puedo cocinar con cebolla...\"", False),
        (top_y - 55, 1, 2, "POST /intent  {query: '...'}",  False),
        (top_y - 80, 2, 3, "POST /match-text  {text: '...'}",  False),
        (top_y - 105, 3, 4, "SELECT ... WHERE lemma ...", False),
        (top_y - 125, 4, 3, "rows[]  ~5ms", True),
        (top_y - 145, 3, 2, "JSON {matches:[...]}  ~165ms", True),
        (top_y - 165, 2, 1, "SSML response  ~200ms", True),
        (top_y - 185, 1, 0, "\"Puedo preparar: Arroz con...\"", True),
    ]

    for (my, fi, ti, lbl, ret) in msgs:
        fx = ax_positions[fi]
        tx = ax_positions[ti]
        # flecha
        d.add(Line(fx, my, tx + (5 if tx < fx else -5), my,
                   strokeColor=C_BLUE, strokeWidth=0.7,
                   strokeDashArray=([3,2] if ret else None)))
        # punta
        if tx > fx:
            d.add(Polygon([tx-5, my+3, tx, my, tx-5, my-3],
                          fillColor=C_BLUE, strokeColor=C_BLUE))
        else:
            d.add(Polygon([tx+5, my+3, tx, my, tx+5, my-3],
                          fillColor=C_BLUE, strokeColor=C_BLUE))
        # etiqueta encima de la flecha
        mx2 = (fx + tx) / 2
        d.add(String(mx2, my + 3, lbl,
                     fontName="Courier", fontSize=5.8, fillColor=C_MID, textAnchor="middle"))

    return d

# ─── SECCION 4.1 ─────────────────────────────────────────────────────────────
def sec_41():
    items = []
    items += h1("4.1", "Descripción Técnica del Sistema")
    items.append(sp(4))
    items.append(bodyj(
        "El sistema implementa un asistente conversacional por voz que permite a usuarios de Thermomix "
        "consultar qué recetas oficiales de Cookidoo pueden preparar con los ingredientes que tienen "
        "disponibles. El pipeline completo integra cinco capas tecnológicas heterogéneas: "
        "la interfaz de voz Alexa, la lógica de negocio en AWS Lambda, un túnel TLS ngrok para "
        "enrutamiento hacia la red local, un servidor FastAPI en Python con motor de matching "
        "por tiers semánticos, y una base de datos PostgreSQL con extensión pg_trgm."
    ))
    items.append(sp(4))
    items.append(h2("Endpoint principal: /match-text"))
    items.append(body("El endpoint recibe texto libre desde Lambda, tokeniza ingredientes con n-gramas golosos y ejecuta matching por tiers:"))
    items.append(sp(3))
    items.append(code_block([
        "// Request JSON schema",
        "{",
        '  "text": "string  // frase libre del usuario vía AMAZON.SearchQuery"',
        "}",
        "",
        "// Response JSON schema",
        "{",
        '  "matches": [',
        '    {',
        '      "recipe_id":   "string",',
        '      "name":        "string",',
        '      "score":       "float   // 1.0 | 0.6 | 0.3 | trgm",',
        '      "matched":     ["string"],  // ingredientes reconocidos',
        '      "missing":     ["string"],  // ingredientes faltantes',
        '      "total_time":  "int | null  // minutos"',
        '    }',
        '  ],',
        '  "not_found":  ["string"],  // tokens no reconocidos -> BD',
        '  "elapsed_ms": "float"',
        "}",
    ]))
    items.append(sp(4))
    items.append(h2("Pipeline de matching por tiers"))
    items.append(bullet("<b>Tier 1.0 — Exacto:</b> comparación directa <font face='Courier'>lemma_canonical = token</font>"))
    items.append(bullet("<b>Tier 0.6 — Variante:</b> edge tipo <font face='Courier'>variant_of</font> (p.ej. nata → crema de leche)"))
    items.append(bullet("<b>Tier 0.3 — Derivado:</b> edge tipo <font face='Courier'>derived_from</font> (p.ej. mermelada → fruta)"))
    items.append(bullet("<b>Fallback pg_trgm:</b> similitud ≥ 0.4 para typos y variantes ortográficas"))
    items.append(sp(4))
    items.append(caption("La BD es la única fuente de verdad: tokens no resueltos van a not_found, nunca se silencian."))
    return items

# ─── SECCION 4.2 ─────────────────────────────────────────────────────────────
def sec_42():
    items = []
    items += h1("4.2", "Fases de Desarrollo")
    items.append(sp(4))
    headers = ["Fase", "Descripción", "Comando / Herramienta", "Estado"]
    col_w = [55, 185, 195, 45]
    rows = [
        ["F1", "Infraestructura BD y esquema",
         "docker compose up -d\npython schema.sql",
         "Completo"],
        ["F2", "Pipeline de ingesta Cookidoo",
         "python ingest.py --batch-size 50\n--skip-existing",
         "Completo"],
        ["F3", "Motor de matching + normalize.py",
         "pytest test_normalize.py\npython match_engine.py",
         "Completo"],
        ["F4", "Servidor FastAPI + endpoints",
         "uvicorn alexa_server:app --reload\nport 8000",
         "Completo"],
        ["F5", "Integración Alexa Skill + Lambda",
         "Alexa Developer Console\naws lambda update-function-code",
         "Completo"],
        ["F6", "Escritura en Cookidoo (save)",
         "python test_cookidoo_add.py\nGET /match-and-save-text",
         "Completo"],
        ["F7", "Ingesta nocturna y robustez",
         "ingest_nocturno.bat\nSAVEPOINT + backoff + re-login",
         "Completo"],
    ]
    # Formatear filas con Courier para la columna de comando
    data_rows = []
    for r in rows:
        cmd_para = Paragraph(f'<font face="Courier" size="7.5">{r[2].replace(chr(10),"<br/>")}</font>', STYLES["V3TdCell"])
        data_rows.append([
            Paragraph(r[0], STYLES["V3TdCode"]),
            Paragraph(r[1], STYLES["V3TdCell"]),
            cmd_para,
            Paragraph(r[3], STYLES["V3TdCell"]),
        ])
    header_cells = [Paragraph(h.upper(), STYLES["V3ThCell"]) for h in headers]
    t = Table([header_cells] + data_rows, colWidths=col_w)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), white),
        ("LINEBELOW", (0,0), (-1,0), 1.5, C_BLUE),
        ("LINEBELOW", (0,1), (-1,-1), 0.3, C_BORDER),
        ("LEFTPADDING", (0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    items.append(t)
    return items

# ─── SECCION 4.3 ─────────────────────────────────────────────────────────────
def sec_43():
    items = []
    items += h1("4.3", "Problemas Resueltos (con trazabilidad)")
    items.append(sp(4))
    headers = ["Problema", "Causa raíz", "Solución aplicada", "Commit/PR", "T. perdido"]
    col_w = [80, 110, 130, 90, 70]
    rows = [
        ["asyncpg incompatible Python 3.14",
         "Loop policy no soportado en win32",
         "Migrar a psycopg[binary] + WindowsSelectorEventLoopPolicy",
         "commit 9c59e52",
         "~3 h"],
        ["Puerto 5432 ocupado",
         "Postgres nativo Windows en 5432",
         "Mapear contenedor a 5433 en docker-compose.yml",
         "commit 613efa1",
         "~1 h"],
        ["ngrok URL cambia en cada reinicio",
         "Plan gratuito asigna URL aleatoria",
         "Subdominio reservado underdone-snide-onstage.ngrok-free.dev",
         "encender.md §2",
         "~0.5 h"],
        ["Cookidoo /search trae recetas no-ES",
         "Endpoint filtra por mercado Iberia, no idioma",
         "Filtrar raw.language=='es'; VARIETY_QUERIES hispanas",
         "commit 20c3dc3",
         "~4 h"],
        ["Ingredientes no canónicos entre recetas",
         "Variantes lexicas: palta/aguacate, nata/crema",
         "normalize.py + ingredient_edges (variant_of/derived_from)",
         "commit 948f178",
         "~6 h"],
        ["Ingesta larga se interrumpe (401 Cookidoo)",
         "Token de sesión expira en runs de 8h+",
         "Re-login automático ante 401 + SAVEPOINT por lote",
         "commit 054f686",
         "~2 h"],
    ]
    data_rows = []
    for r in rows:
        data_rows.append([Paragraph(c, STYLES["V3TdCell"]) for c in r])
    header_cells = [Paragraph(h.upper(), STYLES["V3ThCell"]) for h in headers]
    t = Table([header_cells] + data_rows, colWidths=col_w)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), white),
        ("LINEBELOW", (0,0), (-1,0), 1.5, C_BLUE),
        ("LINEBELOW", (0,1), (-1,-1), 0.3, C_BORDER),
        ("LEFTPADDING", (0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    items.append(t)
    return items

# ─── SECCION 4.4 ─────────────────────────────────────────────────────────────
def sec_44():
    items = []
    items += h1("4.4", "Análisis de Riesgos (estilo CVSS)")
    items.append(sp(4))
    items.append(body("Score = Probabilidad (1-5) × Impacto (1-5). Umbral de acción: Score ≥ 12."))
    items.append(sp(4))
    headers = ["Riesgo", "P (1-5)", "I (1-5)", "Score", "Mitigación"]
    col_w = [120, 45, 45, 45, 225]
    rows = [
        ["Cambio de API Cookidoo (contrato privado)", "3", "5", "15",
         "Wrapper cookidoo-api abstraído; tests de smoke diarios contra /health"],
        ["Caída de ngrok / subdominio revocado", "2", "4", "8",
         "Subdominio reservado; fallback a IP pública con port-forward"],
        ["Acumulación de tokens no reconocidos", "4", "3", "12",
         "Monitor /not_found; VARIETY_QUERIES hispanas para enriquecer BD"],
        ["Expiración de sesión Cookidoo en ingesta larga", "4", "2", "8",
         "Re-login automático ante 401 + backoff exponencial"],
        ["Regresión en normalize.py (falsos matches)", "2", "5", "10",
         "Suite pytest test_normalize.py + golden-set de 50 ingredientes"],
        ["Latencia p95 > 500ms en prod", "2", "4", "8",
         "pg_trgm index GIN; consulta cubierta por índice compuesto"],
    ]
    data_rows = []
    for r in rows:
        score = int(r[3])
        score_color = "#ef5350" if score >= 12 else "#ff9800" if score >= 8 else "#69f0ae"
        data_rows.append([
            Paragraph(r[0], STYLES["V3TdCell"]),
            Paragraph(r[1], STYLES["V3TdCell"]),
            Paragraph(r[2], STYLES["V3TdCell"]),
            Paragraph(f'<font color="{score_color}"><b>{r[3]}</b></font>', STYLES["V3TdCell"]),
            Paragraph(r[4], STYLES["V3TdCell"]),
        ])
    header_cells = [Paragraph(h.upper(), STYLES["V3ThCell"]) for h in headers]
    t = Table([header_cells] + data_rows, colWidths=col_w)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), white),
        ("LINEBELOW", (0,0), (-1,0), 1.5, C_BLUE),
        ("LINEBELOW", (0,1), (-1,-1), 0.3, C_BORDER),
        ("LEFTPADDING", (0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    items.append(t)
    return items

# ─── SECCION 4.5 ─────────────────────────────────────────────────────────────
def sec_45():
    items = []
    items += h1("4.5", "Dependencias Técnicas (requirements.txt style)")
    items.append(sp(4))
    # Split in two visual groups
    items.append(h2("Backend Python"))
    items.append(sp(2))
    py_deps = [
        ("fastapi", "0.135.1", "Framework ASGI para endpoints REST"),
        ("uvicorn", "0.42.0", "Servidor ASGI, modo reload en desarrollo"),
        ("psycopg[binary]", "3.3.3", "Driver Postgres async (sustituye asyncpg en Py 3.14)"),
        ("python-dotenv", "1.2.2", "Carga .env (credenciales excluidas del repo)"),
        ("cookidoo-api", "0.16.0", "Cliente scraping sesión Cookidoo (guardar recetas)"),
        ("aiohttp", "3.13.3", "HTTP async para ingesta y re-login"),
        ("isodate", "0.7.2", "Parseo duración ISO 8601 de recetas (PT45M)"),
        ("Jinja2", "3.1.6", "Templates HTML para interfaz web auxiliar"),
        ("python-multipart", "0.0.22", "Form data en endpoints FastAPI"),
    ]
    headers = ["Paquete", "Versión", "Rol en el sistema"]
    col_w = [130, 60, 290]
    rows = [[Paragraph(f'<font face="Courier">{p[0]}</font>', STYLES["V3TdCode"]),
             Paragraph(f'<font face="Courier">{p[1]}</font>', STYLES["V3TdCode"]),
             Paragraph(p[2], STYLES["V3TdCell"])] for p in py_deps]
    header_cells = [Paragraph(h.upper(), STYLES["V3ThCell"]) for h in headers]
    t = Table([header_cells] + rows, colWidths=col_w)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), white),
        ("LINEBELOW", (0,0), (-1,0), 1.5, C_BLUE),
        ("LINEBELOW", (0,1), (-1,-1), 0.3, C_BORDER),
        ("LEFTPADDING", (0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    items.append(t)
    items.append(sp(10))
    items.append(h2("Infraestructura y runtime"))
    infra = [
        ("PostgreSQL", "15 (Docker)", "BD relacional + extensión pg_trgm para similitud textual"),
        ("Node.js", "18.x (Lambda)", "Runtime AWS Lambda para integración Alexa"),
        ("ngrok", "3.x (free)", "Túnel TLS con subdominio reservado fijo"),
        ("Docker / Compose", "24.x", "Contenerización Postgres en puerto 5433"),
        ("Python", "3.14 (Windows)", "Runtime backend; requiere WindowsSelectorEventLoopPolicy"),
        ("Alexa Skills Kit", "SDK v2", "Modelo de voz; intents vía AMAZON.SearchQuery"),
    ]
    rows2 = [[Paragraph(f'<font face="Courier">{p[0]}</font>', STYLES["V3TdCode"]),
              Paragraph(f'<font face="Courier">{p[1]}</font>', STYLES["V3TdCode"]),
              Paragraph(p[2], STYLES["V3TdCell"])] for p in infra]
    header_cells2 = [Paragraph(h.upper(), STYLES["V3ThCell"]) for h in headers]
    t2 = Table([header_cells2] + rows2, colWidths=col_w)
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), white),
        ("LINEBELOW", (0,0), (-1,0), 1.5, C_BLUE),
        ("LINEBELOW", (0,1), (-1,-1), 0.3, C_BORDER),
        ("LEFTPADDING", (0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    items.append(t2)
    return items

# ─── SECCION 4.6 ─────────────────────────────────────────────────────────────
def sec_46():
    items = []
    items += h1("4.6", "KPIs y Métricas de Rendimiento")
    items.append(sp(4))
    items.append(bodyj(
        "Valores medidos en entorno de desarrollo local (Windows 11, Postgres en Docker, "
        "ngrok activo). Los umbrales corresponden a requisitos de experiencia de usuario "
        "definidos en la fase de análisis."
    ))
    items.append(sp(6))
    headers = ["KPI", "Valor medido", "Umbral", "Resultado"]
    col_w = [160, 100, 100, 120]

    kpi_data = [
        ("/match-text latencia p95",        "~165 ms",   "≤ 500 ms",  True),
        ("/match-and-save-text (1ª vez)",    "~2 000 ms", "≤ 3 000 ms",True),
        ("/match-and-save-text (cached)",    "~700 ms",   "≤ 1 500 ms",True),
        ("Recetas en BD",                   "2 639",     "≥ 2 000",   True),
        ("Ingredientes canónicos",           "1 652",     "≥ 1 500",   True),
        ("Recetas huérfanas (0 ingred.)",   "0",         "= 0",       True),
        ("Edges semánticos (variant/deriv)","28",        "≥ 10",      True),
        ("Casos de prueba voz OK",          "10 / 10",   "10 / 10",   True),
        ("Cobertura normalize.py",          "≥ 95 %",    "≥ 90 %",    True),
        ("Disponibilidad ngrok (manual)",   "99 %",      "≥ 95 %",    True),
    ]

    data_rows = []
    for (kpi, val, thr, ok) in kpi_data:
        res_cell = Paragraph(
            f'<font color="{"#1b5e20" if ok else "#ef5350"}"><b>{"PASS" if ok else "FAIL"}</b></font>',
            STYLES["V3TdCell"]
        )
        bg_color = HexColor("#e8f5e9") if ok else HexColor("#ffebee")
        data_rows.append([
            Paragraph(f'<font face="Courier" size="8">{kpi}</font>', STYLES["V3TdCell"]),
            Paragraph(f'<font face="Courier" size="8"><b>{val}</b></font>', STYLES["V3TdCell"]),
            Paragraph(f'<font face="Courier" size="8">{thr}</font>', STYLES["V3TdCell"]),
            res_cell,
        ])

    header_cells = [Paragraph(h.upper(), STYLES["V3ThCell"]) for h in headers]
    t = Table([header_cells] + data_rows, colWidths=col_w)

    style = [
        ("BACKGROUND", (0,0), (-1,0), white),
        ("LINEBELOW", (0,0), (-1,0), 1.5, C_BLUE),
        ("LINEBELOW", (0,1), (-1,-1), 0.3, C_BORDER),
        ("LEFTPADDING", (0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ]
    # Colorear fondo columna resultado
    for i, (_, _, _, ok) in enumerate(kpi_data):
        row_i = i + 1
        bg = HexColor("#e8f5e9") if ok else HexColor("#ffebee")
        style.append(("BACKGROUND", (3, row_i), (3, row_i), bg))

    t.setStyle(TableStyle(style))
    items.append(t)
    items.append(sp(6))
    items.append(caption(
        "Todos los KPIs en estado PASS. La latencia de /match-text se mantiene ~3× "
        "por debajo del umbral gracias al índice GIN de pg_trgm y a las consultas cubieras."
    ))
    return items

# ─── SECCION 4.7 ─────────────────────────────────────────────────────────────
def sec_47():
    items = []
    items += h1("4.7", "Especificaciones Técnicas Detalladas")
    items.append(sp(4))

    # 4.7a: Esquema BD con SQL real
    items.append(h2("4.7a — Esquema de Base de Datos (SQL real)"))
    items.append(sp(3))
    sql_lines = [
        "-- Tabla principal de recetas",
        "CREATE TABLE recipes (",
        "    id          TEXT PRIMARY KEY,",
        "    name        TEXT NOT NULL,",
        "    total_time  INT,",
        "    raw_json    JSONB,",
        "    fetched_at  TIMESTAMPTZ DEFAULT NOW()",
        ");",
        "",
        "-- Ingredientes canónicos (lema normalizado)",
        "CREATE TABLE ingredients (",
        "    id               SERIAL PRIMARY KEY,",
        "    lemma_canonical  TEXT UNIQUE NOT NULL,",
        "    name_display     TEXT NOT NULL",
        ");",
        "",
        "-- Relación N:M receta ↔ ingrediente",
        "CREATE TABLE recipe_ingredients (",
        "    recipe_id      TEXT REFERENCES recipes(id),",
        "    ingredient_id  INT  REFERENCES ingredients(id),",
        "    description    TEXT,",
        "    PRIMARY KEY (recipe_id, ingredient_id)",
        ");",
        "",
        "-- Grafo semántico de ingredientes",
        "CREATE TABLE ingredient_edges (",
        "    child_lemma   TEXT,",
        "    parent_lemma  TEXT,",
        "    relation      TEXT CHECK (relation IN ('variant_of','derived_from')),",
        "    PRIMARY KEY (child_lemma, parent_lemma, relation)",
        ");",
        "",
        "-- Indice de similitud textual (pg_trgm)",
        "CREATE EXTENSION IF NOT EXISTS pg_trgm;",
        "CREATE INDEX idx_ingredients_trgm",
        "    ON ingredients USING GIN (lemma_canonical gin_trgm_ops);",
    ]
    items.append(code_block(sql_lines))
    items.append(sp(10))

    # 4.7b: Interfaz Lambda -> FastAPI (JSON)
    items.append(h2("4.7b — Interfaz Lambda → FastAPI (JSON de ejemplo)"))
    items.append(sp(3))
    req_json = [
        "// POST /match-text  — Request",
        '{',
        '  "text": "tengo cebolla, zanahoria y pechuga de pollo"',
        '}',
        "",
        "// POST /match-text  — Response (fragmento)",
        '{',
        '  "matches": [',
        '    {',
        '      "recipe_id":  "r-es-1234",',
        '      "name":       "Pollo al ajillo con verduras",',
        '      "score":      1.0,',
        '      "matched":    ["pechuga de pollo", "cebolla", "zanahoria"],',
        '      "missing":    ["ajo"],',
        '      "total_time": 35',
        '    }',
        '  ],',
        '  "not_found":  [],',
        '  "elapsed_ms": 163.4',
        '}',
    ]
    items.append(code_block(req_json))
    items.append(sp(10))

    # 4.7c: Interfaz Alexa (Intent + Slot)
    items.append(h2("4.7c — Modelo de Interacción Alexa (extracto JSON)"))
    items.append(sp(3))
    alexa_json = [
        "// Alexa Interaction Model — Intent BuscarRecetasIntent",
        '{',
        '  "name": "BuscarRecetasIntent",',
        '  "slots": [',
        '    {',
        '      "name": "query",',
        '      "type": "AMAZON.SearchQuery"',
        '    }',
        '  ],',
        '  "samples": [',
        '    "que puedo cocinar con {query}",',
        '    "tengo {query} que puedo preparar",',
        '    "recetas con {query}"',
        '  ]',
        '}',
        "",
        "// Nota: tokenización vive en backend (_greedy_ngram_match)",
        "// NO hay SlotType de ingredientes en el modelo Alexa.",
    ]
    items.append(code_block(alexa_json))
    items.append(sp(10))

    # 4.7d: normalize.py pipeline
    items.append(h2("4.7d — Pipeline de normalización (normalize.py)"))
    items.append(sp(3))
    items.append(bodyj(
        "El módulo <font face='Courier'>normalize.py</font> aplica una secuencia determinista de "
        "transformaciones para canonicalizar cualquier mención de ingrediente a su "
        "<font face='Courier'>lemma_canonical</font> almacenado en BD:"
    ))
    steps = [
        ("1. Unicode NFC + minúsculas", "Elimina variantes de acentuación y casing"),
        ("2. Strip cuantificadores", "Elimina '200g de', 'una cucharada de', etc."),
        ("3. Eliminar modificadores", "Elimina 'fresco', 'troceado', 'sin hueso', etc."),
        ("4. Preservar compounds", "Mantiene 'pechuga de pollo', 'aceite de oliva', etc."),
        ("5. Lematización básica", "Singularizar plurales regulares (-s, -es)"),
        ("6. Lookup BD", "Busca lemma en ingredients; si no, anota en not_found"),
    ]
    headers_n = ["Paso", "Transformación", "Propósito"]
    col_w_n = [35, 160, 285]
    rows_n = []
    for i, (step_name, purpose) in enumerate(steps):
        rows_n.append([
            Paragraph(f'<font face="Courier">{i+1}</font>', STYLES["V3TdCode"]),
            Paragraph(f'<font face="Courier">{step_name}</font>', STYLES["V3TdCode"]),
            Paragraph(purpose, STYLES["V3TdCell"]),
        ])
    header_cells_n = [Paragraph(h.upper(), STYLES["V3ThCell"]) for h in headers_n]
    t_n = Table([header_cells_n] + rows_n, colWidths=col_w_n)
    t_n.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), white),
        ("LINEBELOW", (0,0), (-1,0), 1.5, C_BLUE),
        ("LINEBELOW", (0,1), (-1,-1), 0.3, C_BORDER),
        ("LEFTPADDING", (0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    items.append(t_n)
    items.append(sp(10))

    # Diagrama de secuencia
    items.append(h2("4.7e — Diagrama de Secuencia del Flujo Principal"))
    items.append(sp(4))
    items.append(fig_secuencia())
    items.append(sp(4))
    items.append(caption(
        "Figura 4 — Diagrama de secuencia simplificado: desde la utterance de voz hasta la "
        "respuesta SSML de Alexa. Latencias orientativas medidas en entorno local."
    ))
    return items

# ─── PORTADA ─────────────────────────────────────────────────────────────────
def portada():
    items = []
    items.append(sp(60))
    # Linea azul decorativa
    items.append(HRFlowable(width="100%", thickness=3, color=C_BLUE, spaceAfter=20))
    items.append(Paragraph(
        '<font color="#0288d1" size="11"><b>TFG — ASISTENTE CONVERSACIONAL THERMOMIX-ALEXA</b></font>',
        ParagraphStyle("V3Cover1", fontName="Helvetica-Bold", fontSize=11,
                       textColor=C_BLUE, alignment=TA_LEFT)
    ))
    items.append(sp(8))
    items.append(Paragraph(
        '<font size="26" color="#37474f"><b>Sección 4</b></font>',
        ParagraphStyle("V3Cover2", fontName="Helvetica-Bold", fontSize=26,
                       textColor=C_SLATE, alignment=TA_LEFT)
    ))
    items.append(sp(4))
    items.append(Paragraph(
        '<font size="18" color="#37474f">Diseño del Proyecto</font>',
        ParagraphStyle("V3Cover3", fontName="Helvetica", fontSize=18,
                       textColor=C_SLATE, alignment=TA_LEFT)
    ))
    items.append(sp(16))
    items.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=16))

    meta = [
        ("Pipeline", "Alexa Skill → AWS Lambda (Node.js) → ngrok → FastAPI (Python) → PostgreSQL :5433"),
        ("Base de datos", "2 639 recetas · 1 652 ingredientes · 28 edges semánticos · pg_trgm"),
        ("Matching", "Tiers 1.0 (exacto) · 0.6 (variant_of) · 0.3 (derived_from) · fallback trgm"),
        ("Autor", "Andrés Carrero Fraile"),
        ("Fecha", datetime.date.today().strftime("%d %B %Y")),
        ("Versión", "V3 — Técnico Minimalista"),
    ]
    for key, val in meta:
        items.append(Paragraph(
            f'<font face="Courier" size="8" color="#546e7a">{key.upper():<16}</font>'
            f'<font face="Courier" size="8" color="#37474f">{val}</font>',
            ParagraphStyle("V3CoverMeta", fontName="Courier", fontSize=8,
                           textColor=C_SLATE, leading=14)
        ))
    items.append(sp(30))
    items.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=8))
    items.append(PageBreak())
    return items

# ─── BUILD ────────────────────────────────────────────────────────────────────
def build(output_path):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=2.5*cm, rightMargin=2.5*cm,
        topMargin=2.8*cm,  bottomMargin=2.5*cm,
        title="Sección 4 — Diseño del Proyecto (V3 Técnico Minimalista)",
        author="Andrés Carrero Fraile",
    )

    story = []

    # Portada
    story += portada()

    # Indice rapido (texto)
    story += h1("", "Índice")
    toc_items = [
        "4.1  Descripción Técnica del Sistema",
        "4.2  Fases de Desarrollo",
        "4.3  Problemas Resueltos (con trazabilidad)",
        "4.4  Análisis de Riesgos (CVSS-style)",
        "4.5  Dependencias Técnicas",
        "4.6  KPIs y Métricas de Rendimiento",
        "4.7  Especificaciones Técnicas Detalladas",
    ]
    for item in toc_items:
        story.append(Paragraph(
            f'<font face="Courier" size="9" color="#0288d1">›</font>  '
            f'<font face="Courier" size="9" color="#37474f">{item}</font>',
            STYLES["V3Body"]
        ))
    story.append(sp(6))
    story.append(PageBreak())

    # Figuras 1 y 2
    story += h1("", "Diagramas de Arquitectura")
    story.append(sp(6))
    story.append(fig_arquitectura())
    story.append(sp(4))
    story.append(caption(
        "Figura 1 — Arquitectura: Grafo de dependencias del pipeline completo. "
        "Estilo wireframe/blueprint: bordes finos, sin relleno, flechas en azul eléctrico."
    ))
    story.append(sp(16))
    story.append(fig_er())
    story.append(sp(4))
    story.append(caption(
        "Figura 2 — Modelo Entidad-Relación estilo grid técnico. "
        "Atributos con tipo de dato en Courier; relaciones con notación textual 1:N."
    ))
    story.append(sp(10))
    story.append(h2("Figura 3 — Despliegue e Infraestructura"))
    story.append(sp(4))
    story.append(fig_despliegue())
    story.append(sp(4))

    # Tabla de infraestructura (Fig 3)
    infra_headers = ["Nodo", "Tecnología", "Puerto / Protocolo"]
    col_w_i = [100, 180, 200]
    infra_rows = [
        ["Usuario final", "Alexa Echo / App Alexa", "Voz / HTTPS Alexa API"],
        ["Alexa Cloud", "Alexa Skills Kit (ASK) v2", "HTTPS → Lambda ARN"],
        ["AWS Lambda", "Node.js 18.x runtime", "HTTPS POST → ngrok URL"],
        ["ngrok tunnel", "ngrok v3, subdominio fijo", "TLS 443 → localhost:8000"],
        ["Backend FastAPI", "Python 3.14 + uvicorn", "HTTP localhost:8000"],
        ["Base de datos", "PostgreSQL 15 (Docker)", "TCP localhost:5433"],
    ]
    story.append(mini_table(infra_headers, infra_rows, col_w_i))
    story.append(caption(
        "Figura 3 — Tabla de infraestructura: nodo, tecnología y protocolo por capa."
    ))
    story.append(sp(10))

    # Matriz de trazabilidad casos de uso (Fig 4 parte 1)
    story.append(h2("Figura 4 — Matriz de Trazabilidad Actor × Caso de Uso"))
    story.append(sp(4))
    uc_headers = ["Caso de Uso", "Usuario Voz", "Lambda", "FastAPI", "PostgreSQL"]
    col_w_uc = [160, 60, 60, 70, 70]
    uc_rows = [
        ["Consultar recetas por ingredientes", "✓", "✓", "✓", "✓"],
        ["Guardar receta en colección",         "✓", "✓", "✓", "–"],
        ["Listar ingredientes disponibles",     "✓", "✓", "✓", "✓"],
        ["Receta por voz (nombre exacto)",      "✓", "✓", "✓", "✓"],
        ["Fallback trgm (typo ingrediente)",    "–", "–", "✓", "✓"],
    ]
    story.append(mini_table(uc_headers, uc_rows, col_w_uc))
    story.append(caption("Figura 4a — Matriz de trazabilidad Actor × Caso de Uso."))
    story.append(PageBreak())

    # Secciones 4.1 - 4.7
    story += sec_41()
    story.append(PageBreak())
    story += sec_42()
    story.append(PageBreak())
    story += sec_43()
    story.append(PageBreak())
    story += sec_44()
    story.append(PageBreak())
    story += sec_45()
    story.append(PageBreak())
    story += sec_46()
    story.append(PageBreak())
    story += sec_47()

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"PDF generado: {output_path}")

# ─── MAIN ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import os
    output = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "Seccion4_V3_Tecnica.pdf")
    build(output)
