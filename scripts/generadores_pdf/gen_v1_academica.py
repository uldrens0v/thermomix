# gen_v1_academica.py
# Genera Seccion4_V1_Academica.pdf — Seccion 4: Diseno del Proyecto (TFG Thermomix-Alexa)

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    KeepTogether, HRFlowable
)
from reportlab.graphics.shapes import (
    Drawing, Rect, Line, String, Polygon, Circle, Group,
    Path, PolyLine
)
from reportlab.graphics import renderPDF
from reportlab.platypus.flowables import Flowable

# ---------------------------------------------------------------------------
# PALETA
# ---------------------------------------------------------------------------
C_NAVY   = colors.HexColor('#1a3a5c')
C_ORANGE = colors.HexColor('#e8702a')
C_BGRAY  = colors.HexColor('#f0f4f8')
C_MBLU   = colors.HexColor('#5b8db8')
C_BORD   = colors.HexColor('#c8d8e8')
C_WHITE  = colors.white
C_LGRAY  = colors.HexColor('#e8eef4')
C_DGRAY  = colors.HexColor('#555555')
C_BLACK  = colors.black

PAGE_W, PAGE_H = A4
MARGIN_L = 2.5 * cm
MARGIN_R = 2.0 * cm
MARGIN_T = 2.5 * cm
MARGIN_B = 2.0 * cm
USABLE_W = PAGE_W - MARGIN_L - MARGIN_R

# ---------------------------------------------------------------------------
# ESTILOS
# ---------------------------------------------------------------------------
_ss = getSampleStyleSheet()

def _style(name, parent='Normal', **kw):
    s = ParagraphStyle(name, parent=_ss[parent], **kw)
    return s

MyNormal = _style('MyNormal', fontName='Helvetica', fontSize=10, leading=14,
                  textColor=C_BLACK, spaceAfter=4)
MyJustify = _style('MyJustify', fontName='Helvetica', fontSize=10, leading=14,
                   textColor=C_BLACK, alignment=TA_JUSTIFY, spaceAfter=6)
MyH1 = _style('MyH1', fontName='Helvetica-Bold', fontSize=14, leading=18,
              textColor=C_NAVY, spaceBefore=14, spaceAfter=6)
MyH2 = _style('MyH2', fontName='Helvetica-Bold', fontSize=12, leading=16,
              textColor=C_ORANGE, spaceBefore=10, spaceAfter=5)
MyH3 = _style('MyH3', fontName='Helvetica-Oblique', fontSize=11, leading=14,
              textColor=C_MBLU, spaceBefore=8, spaceAfter=4)
MyCaption = _style('MyCaption', fontName='Helvetica-Oblique', fontSize=9, leading=12,
                   textColor=C_DGRAY, alignment=TA_CENTER, spaceAfter=8)
MyBullet = _style('MyBullet', fontName='Helvetica', fontSize=10, leading=14,
                  textColor=C_BLACK, leftIndent=16, bulletIndent=4, spaceAfter=3)
MyCode = _style('MyCode', fontName='Courier', fontSize=9, leading=12,
                textColor=colors.HexColor('#2c2c2c'), backColor=colors.HexColor('#f5f5f5'),
                leftIndent=12, spaceAfter=6)
MySmall = _style('MySmall', fontName='Helvetica', fontSize=8.5, leading=12,
                 textColor=C_DGRAY)

# ---------------------------------------------------------------------------
# TABLA HELPERS
# ---------------------------------------------------------------------------
def make_table(data, col_widths, header_row=True, alt_rows=True):
    t = Table(data, colWidths=col_widths, repeatRows=1 if header_row else 0)
    style_cmds = [
        ('GRID',      (0,0), (-1,-1), 0.5, C_BORD),
        ('FONTNAME',  (0,0), (-1,0),  'Helvetica-Bold'),
        ('FONTSIZE',  (0,0), (-1,-1), 9),
        ('LEADING',   (0,0), (-1,-1), 12),
        ('ROWBACKGROUNDS', (0,0), (-1,0), [C_NAVY]),
        ('TEXTCOLOR', (0,0), (-1,0), C_WHITE),
        ('VALIGN',    (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING',(0,0), (-1,-1), 4),
        ('BOTTOMPADDING',(0,0), (-1,-1), 4),
        ('LEFTPADDING',(0,0), (-1,-1), 5),
        ('RIGHTPADDING',(0,0), (-1,-1), 5),
    ]
    if alt_rows:
        for i in range(1, len(data)):
            bg = C_LGRAY if i % 2 == 0 else C_WHITE
            style_cmds.append(('ROWBACKGROUNDS', (0,i), (-1,i), [bg]))
    t.setStyle(TableStyle(style_cmds))
    return t

# ---------------------------------------------------------------------------
# CABECERA / PIE (canvas callbacks)
# ---------------------------------------------------------------------------
SECTION_TITLE = "4. Diseno del Proyecto"

def draw_header(canvas, doc):
    canvas.saveState()
    # Rectángulo azul marino superior
    hh = 1.1 * cm
    canvas.setFillColor(C_NAVY)
    canvas.rect(0, PAGE_H - hh, PAGE_W, hh, fill=1, stroke=0)
    canvas.setFont('Helvetica-Bold', 10)
    canvas.setFillColor(C_WHITE)
    canvas.drawString(MARGIN_L, PAGE_H - hh + 0.35*cm, SECTION_TITLE)
    # Número de página a la derecha
    page_num = f"Pag. {doc.page}"
    canvas.drawRightString(PAGE_W - MARGIN_R, PAGE_H - hh + 0.35*cm, page_num)
    canvas.restoreState()

def draw_footer(canvas, doc):
    canvas.saveState()
    # Línea naranja fina
    canvas.setStrokeColor(C_ORANGE)
    canvas.setLineWidth(1.5)
    canvas.line(MARGIN_L, MARGIN_B - 0.3*cm, PAGE_W - MARGIN_R, MARGIN_B - 0.3*cm)
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(C_DGRAY)
    canvas.drawString(MARGIN_L, MARGIN_B - 0.65*cm,
                      "TFG: Asistente Conversacional Thermomix-Alexa  |  Andres Garcia  |  2026")
    canvas.restoreState()

def on_page(canvas, doc):
    draw_header(canvas, doc)
    draw_footer(canvas, doc)

# ---------------------------------------------------------------------------
# FIGURA 1 — Arquitectura de componentes
# ---------------------------------------------------------------------------
def fig_arquitectura():
    W, H = USABLE_W, 200
    d = Drawing(W, H)

    boxes = [
        ("Usuario", C_MBLU),
        ("Alexa\nSkill", C_NAVY),
        ("Lambda\nNode.js", C_NAVY),
        ("ngrok", C_MBLU),
        ("FastAPI\nPython", C_NAVY),
        ("PostgreSQL", C_ORANGE),
    ]
    n = len(boxes)
    bw = 68; bh = 40; gap = (W - n*bw) / (n + 1)
    y_center = H * 0.62

    positions = []
    for i, (label, col) in enumerate(boxes):
        x = gap + i*(bw + gap)
        y = y_center - bh/2
        positions.append((x, y))
        d.add(Rect(x, y, bw, bh, fillColor=col, strokeColor=C_WHITE,
                   strokeWidth=1.2, rx=4, ry=4))
        lines = label.split('\n')
        for j, ln in enumerate(lines):
            offset = 6 if len(lines)==2 else 14
            d.add(String(x + bw/2, y + bh - offset - j*12, ln,
                         fontName='Helvetica-Bold', fontSize=8,
                         fillColor=C_WHITE, textAnchor='middle'))

    # Flechas horizontales entre cajas
    labels_arr = ["voz", "HTTPS", "tunnel", "HTTP", "SQL"]
    for i in range(len(positions)-1):
        x0 = positions[i][0] + bw
        x1 = positions[i+1][0]
        ymid = y_center
        d.add(Line(x0, ymid, x1, ymid, strokeColor=C_ORANGE, strokeWidth=1.5))
        # punta de flecha
        d.add(Polygon([x1, ymid, x1-7, ymid+4, x1-7, ymid-4],
                      fillColor=C_ORANGE, strokeColor=C_ORANGE))
        lbl = labels_arr[i]
        mx = (x0 + x1)/2
        d.add(String(mx, ymid + 5, lbl, fontName='Helvetica', fontSize=7,
                     fillColor=C_DGRAY, textAnchor='middle'))

    # Caja Cookidoo API debajo de Lambda
    lambda_idx = 2
    lx, ly = positions[lambda_idx]
    cw = 74; ch = 32
    cx_box = lx + bw/2 - cw/2
    cy_box = H * 0.08
    d.add(Rect(cx_box, cy_box, cw, ch, fillColor=colors.HexColor('#6aaa64'),
               strokeColor=C_WHITE, strokeWidth=1, rx=4, ry=4))
    d.add(String(cx_box + cw/2, cy_box + ch/2 + 4, "Cookidoo",
                 fontName='Helvetica-Bold', fontSize=8, fillColor=C_WHITE, textAnchor='middle'))
    d.add(String(cx_box + cw/2, cy_box + ch/2 - 7, "API (HTTPS)",
                 fontName='Helvetica', fontSize=7, fillColor=C_WHITE, textAnchor='middle'))
    # Flecha punteada Lambda -> Cookidoo
    arr_x = lx + bw/2
    arr_y0 = ly
    arr_y1 = cy_box + ch
    # Simular punteado con segmentos
    seg = 5
    yy = arr_y1
    while yy < arr_y0:
        d.add(Line(arr_x, yy, arr_x, min(yy+seg, arr_y0),
                   strokeColor=colors.HexColor('#6aaa64'), strokeWidth=1.2,
                   strokeDashArray=[3, 3]))
        yy += seg*2
    d.add(String(arr_x + 5, (arr_y0+arr_y1)/2, "save/fetch",
                 fontName='Helvetica-Oblique', fontSize=7,
                 fillColor=colors.HexColor('#6aaa64'), textAnchor='start'))

    # Título de figura en el diagrama
    d.add(String(W/2, H - 12, "Figura 1 — Arquitectura de componentes del sistema",
                 fontName='Helvetica-Oblique', fontSize=8,
                 fillColor=C_DGRAY, textAnchor='middle'))
    return d

# ---------------------------------------------------------------------------
# FIGURA 2 — Diagrama E/R
# ---------------------------------------------------------------------------
def fig_er():
    W, H = USABLE_W, 260
    d = Drawing(W, H)

    # Entidades: (nombre, x, y, attrs)
    entities = [
        ("recipes", 0.05*W, 0.58*H, ["id (PK)", "cookidoo_id", "title", "url", "language"]),
        ("ingredients", 0.55*W, 0.58*H, ["id (PK)", "canonical_name", "normalized"]),
        ("recipe_ingredients", 0.30*W, 0.12*H, ["recipe_id (FK)", "ingredient_id (FK)", "raw_text", "quantity"]),
        ("ingredient_edges", 0.70*W, 0.12*H, ["id (PK)", "from_id (FK)", "to_id (FK)", "edge_type", "weight"]),
    ]

    ew = 115; eh_base = 18; row_h = 13
    entity_rects = {}

    for (ename, ex, ey, attrs) in entities:
        total_h = eh_base + len(attrs)*row_h + 4
        # Cabecera
        d.add(Rect(ex, ey, ew, eh_base, fillColor=C_NAVY, strokeColor=C_NAVY, rx=2, ry=2))
        d.add(String(ex + ew/2, ey + 5, ename, fontName='Helvetica-Bold', fontSize=9,
                     fillColor=C_WHITE, textAnchor='middle'))
        # Cuerpo
        d.add(Rect(ex, ey - len(attrs)*row_h - 4, ew, len(attrs)*row_h + 4,
                   fillColor=C_WHITE, strokeColor=C_BORD))
        for ai, attr in enumerate(attrs):
            ay = ey - (ai+1)*row_h + 2
            fn = 'Helvetica-Bold' if 'PK' in attr else 'Helvetica'
            d.add(String(ex + 6, ay, attr, fontName=fn, fontSize=7.5,
                         fillColor=C_BLACK, textAnchor='start'))
        entity_rects[ename] = (ex, ey, ew, total_h)

    def center_bottom(ename):
        ex, ey, ew, eh = entity_rects[ename]
        attrs_n = next(len(a) for n,_,_,a in entities if n==ename)
        return ex + ew/2, ey - attrs_n*row_h - 4

    def center_right(ename):
        ex, ey, ew, eh = entity_rects[ename]
        attrs_n = next(len(a) for n,_,_,a in entities if n==ename)
        mid_y = ey - attrs_n*row_h/2
        return ex + ew, mid_y

    def center_left(ename):
        ex, ey, ew, eh = entity_rects[ename]
        attrs_n = next(len(a) for n,_,_,a in entities if n==ename)
        mid_y = ey - attrs_n*row_h/2
        return ex, mid_y

    def center_top(ename):
        ex, ey, ew, eh = entity_rects[ename]
        return ex + ew/2, ey + eh_base

    # Líneas de relación
    # recipes -> recipe_ingredients
    rx, ry = center_bottom("recipes")
    tx, ty = center_top("recipe_ingredients")
    d.add(Line(rx, ry, tx, ty, strokeColor=C_NAVY, strokeWidth=1.2))
    d.add(String(rx+4, (ry+ty)/2, "1", fontName='Helvetica-Bold', fontSize=8, fillColor=C_NAVY))
    d.add(String(tx+4, ty-10, "N", fontName='Helvetica-Bold', fontSize=8, fillColor=C_NAVY))

    # ingredients -> recipe_ingredients
    ix, iy = center_bottom("ingredients")
    d.add(Line(ix, iy, tx + 10, ty, strokeColor=C_NAVY, strokeWidth=1.2))
    d.add(String(ix+4, (iy+ty)/2, "1", fontName='Helvetica-Bold', fontSize=8, fillColor=C_NAVY))
    d.add(String(tx+14, ty-10, "N", fontName='Helvetica-Bold', fontSize=8, fillColor=C_NAVY))

    # ingredients -> ingredient_edges
    ie_left_x, ie_left_y = center_left("ingredient_edges")
    ing_right_x, ing_right_y = center_right("ingredients")
    d.add(Line(ing_right_x, ing_right_y, ie_left_x, ie_left_y,
               strokeColor=C_MBLU, strokeWidth=1.2, strokeDashArray=[4,3]))
    d.add(String((ing_right_x+ie_left_x)/2, ie_left_y + 5, "N:M",
                 fontName='Helvetica-Oblique', fontSize=7.5, fillColor=C_MBLU, textAnchor='middle'))

    d.add(String(W/2, H - 12, "Figura 2 — Diagrama Entidad-Relacion de la base de datos",
                 fontName='Helvetica-Oblique', fontSize=8, fillColor=C_DGRAY, textAnchor='middle'))
    return d

# ---------------------------------------------------------------------------
# FIGURA 3 — Diagrama de despliegue UML
# ---------------------------------------------------------------------------
def fig_despliegue():
    W, H = USABLE_W, 220
    d = Drawing(W, H)

    nodes = [
        ("PC Windows\n(localhost)", 0.04*W, 0.35*H, C_NAVY,
         ["PostgreSQL :5433", "FastAPI :8000"]),
        ("Docker\nContainer", 0.28*W, 0.35*H, C_MBLU,
         ["postgres:16-alpine"]),
        ("ngrok Cloud", 0.52*W, 0.35*H, colors.HexColor('#6aaa64'),
         ["Tunnel HTTPS", "*.ngrok-free.dev"]),
        ("AWS Lambda", 0.76*W, 0.35*H, C_ORANGE,
         ["Node.js 20.x", "Alexa SDK"]),
    ]

    nw = 110; nh = 52; comp_h = 16

    def uml_device(d, x, y, w, h, label, color, comps):
        # Rectángulo principal
        d.add(Rect(x, y, w, h, fillColor=colors.HexColor('#eaf1f8'),
                   strokeColor=color, strokeWidth=1.5))
        # Dos cuadraditos UML en esquina superior derecha
        sq = 8
        d.add(Rect(x+w-sq*2-2, y+h-sq-2, sq, sq, fillColor=color, strokeColor=C_WHITE, strokeWidth=0.5))
        d.add(Rect(x+w-sq-1, y+h-sq*2+2, sq, sq, fillColor=color, strokeColor=C_WHITE, strokeWidth=0.5))
        # Estereotipo
        d.add(String(x+w/2, y+h-sq-8, "<<device>>", fontName='Helvetica-Oblique', fontSize=7,
                     fillColor=color, textAnchor='middle'))
        # Nombre del nodo
        lines = label.split('\n')
        for i, ln in enumerate(lines):
            d.add(String(x+w/2, y+h-20-(i*11), ln, fontName='Helvetica-Bold', fontSize=8.5,
                         fillColor=color, textAnchor='middle'))
        # Componentes dentro
        for ci, comp in enumerate(comps):
            cy = y + (len(comps)-ci-1)*(comp_h+2) + 2
            d.add(Rect(x+8, cy, w-16, comp_h, fillColor=color, strokeColor=C_WHITE,
                       strokeWidth=0.5, rx=2, ry=2))
            d.add(String(x+w/2, cy+4, comp, fontName='Helvetica', fontSize=7,
                         fillColor=C_WHITE, textAnchor='middle'))

    node_positions = []
    for (label, nx, ny, col, comps) in nodes:
        uml_device(d, nx, ny, nw, nh, label, col, comps)
        node_positions.append((nx, ny))

    # Flechas entre nodos
    conn_labels = ["TCP :5433", "HTTP tunnel", "HTTPS"]
    for i in range(len(node_positions)-1):
        x0 = node_positions[i][0] + nw
        x1 = node_positions[i+1][0]
        ymid = node_positions[i][1] + nh/2
        d.add(Line(x0, ymid, x1, ymid, strokeColor=C_DGRAY, strokeWidth=1.2))
        d.add(Polygon([x1, ymid, x1-6, ymid+3, x1-6, ymid-3],
                      fillColor=C_DGRAY, strokeColor=C_DGRAY))
        mx = (x0+x1)/2
        d.add(String(mx, ymid+5, conn_labels[i], fontName='Helvetica', fontSize=7,
                     fillColor=C_DGRAY, textAnchor='middle'))

    # Alexa Device (actor externo)
    ax = 0.04*W; ay = H*0.05
    d.add(Circle(ax+10, ay+20, 8, fillColor=C_MBLU, strokeColor=C_WHITE))
    d.add(String(ax+10, ay+6, "Alexa\nDevice", fontName='Helvetica', fontSize=7,
                 fillColor=C_MBLU, textAnchor='middle'))
    # Flecha Alexa -> Lambda (diagonal)
    lx_lambda = node_positions[3][0]
    ly_lambda = node_positions[3][1] + nh/2
    d.add(Line(ax+18, ay+22, lx_lambda + nw/2, ly_lambda,
               strokeColor=C_ORANGE, strokeWidth=1, strokeDashArray=[4,3]))
    d.add(String((ax+18+lx_lambda+nw/2)/2, (ay+22+ly_lambda)/2+5, "Alexa Request",
                 fontName='Helvetica-Oblique', fontSize=7, fillColor=C_ORANGE, textAnchor='middle'))

    d.add(String(W/2, H-12, "Figura 3 — Diagrama de despliegue UML del sistema",
                 fontName='Helvetica-Oblique', fontSize=8, fillColor=C_DGRAY, textAnchor='middle'))
    return d

# ---------------------------------------------------------------------------
# FIGURA 4 — Casos de uso UML
# ---------------------------------------------------------------------------
def fig_casos_uso():
    W, H = USABLE_W, 230
    d = Drawing(W, H)

    # Marco del sistema
    sys_x = 0.22*W; sys_y = 0.05*H; sys_w = 0.56*W; sys_h = 0.82*H
    d.add(Rect(sys_x, sys_y, sys_w, sys_h, fillColor=colors.HexColor('#f7fbff'),
               strokeColor=C_NAVY, strokeWidth=1.5))
    d.add(String(sys_x + sys_w/2, sys_y + sys_h - 10, "Sistema Thermomix-Alexa",
                 fontName='Helvetica-Bold', fontSize=9, fillColor=C_NAVY, textAnchor='middle'))

    # Casos de uso (elipses como Rect con rx/ry)
    use_cases = [
        ("Consultar recetas\npor ingredientes", sys_x+sys_w*0.3, sys_y+sys_h*0.68),
        ("Guardar receta\nen Cookidoo", sys_x+sys_w*0.3, sys_y+sys_h*0.44),
        ("Busqueda por\ntexto libre", sys_x+sys_w*0.3, sys_y+sys_h*0.20),
        ("Login automatico\nCookidoo", sys_x+sys_w*0.68, sys_y+sys_h*0.38),
    ]
    ew = 105; eh = 30
    uc_centers = []
    for (label, ux, uy) in use_cases:
        cx = ux - ew/2; cy = uy - eh/2
        d.add(Rect(cx, cy, ew, eh, fillColor=C_WHITE, strokeColor=C_NAVY,
                   strokeWidth=1.2, rx=ew/2, ry=eh/2))
        lines = label.split('\n')
        for i, ln in enumerate(lines):
            off = 4 if len(lines)==2 else 10
            d.add(String(ux, uy + off - i*11, ln, fontName='Helvetica', fontSize=8,
                         fillColor=C_NAVY, textAnchor='middle'))
        uc_centers.append((ux, uy))

    def stick_figure(d, cx, cy, label, color):
        # Cabeza
        d.add(Circle(cx, cy+32, 8, fillColor=C_WHITE, strokeColor=color, strokeWidth=1.2))
        # Cuerpo
        d.add(Line(cx, cy+24, cx, cy+8, strokeColor=color, strokeWidth=1.2))
        # Brazos
        d.add(Line(cx-10, cy+18, cx+10, cy+18, strokeColor=color, strokeWidth=1.2))
        # Piernas
        d.add(Line(cx, cy+8, cx-8, cy-4, strokeColor=color, strokeWidth=1.2))
        d.add(Line(cx, cy+8, cx+8, cy-4, strokeColor=color, strokeWidth=1.2))
        d.add(String(cx, cy-16, label, fontName='Helvetica-Bold', fontSize=8,
                     fillColor=color, textAnchor='middle'))

    # Actor Usuario (izquierda)
    usr_x = 0.08*W; usr_y = H * 0.52
    stick_figure(d, usr_x, usr_y, "Usuario", C_NAVY)

    # Actor Cookidoo API (derecha)
    api_x = 0.92*W; api_y = H * 0.38
    stick_figure(d, api_x, api_y, "Cookidoo\nAPI", colors.HexColor('#6aaa64'))

    # Líneas de asociación Usuario -> UCs
    for i in range(3):
        ux, uy = uc_centers[i]
        d.add(Line(usr_x+10, usr_y+20, ux - ew/2, uy, strokeColor=C_DGRAY, strokeWidth=1))

    # Líneas Cookidoo API -> UC login
    ux4, uy4 = uc_centers[3]
    d.add(Line(api_x-10, api_y+20, ux4+ew/2, uy4, strokeColor=colors.HexColor('#6aaa64'), strokeWidth=1))

    # <<include>> Guardar -> Login
    ux2, uy2 = uc_centers[1]
    ux4, uy4 = uc_centers[3]
    d.add(Line(ux2+ew/2, uy2, ux4-ew/2, uy4, strokeColor=C_MBLU, strokeWidth=1,
               strokeDashArray=[4,3]))
    mid_ix = (ux2+ew/2 + ux4-ew/2)/2
    mid_iy = (uy2+uy4)/2
    d.add(String(mid_ix, mid_iy+5, "<<include>>", fontName='Helvetica-Oblique', fontSize=7,
                 fillColor=C_MBLU, textAnchor='middle'))

    d.add(String(W/2, H-12, "Figura 4 — Diagrama de casos de uso UML",
                 fontName='Helvetica-Oblique', fontSize=8, fillColor=C_DGRAY, textAnchor='middle'))
    return d

# ---------------------------------------------------------------------------
# DOCUMENTO PRINCIPAL
# ---------------------------------------------------------------------------
def build_pdf(output_path):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 0.8*cm,
        bottomMargin=MARGIN_B + 0.8*cm,
        title="Seccion 4 - Diseno del Proyecto",
        author="Andres Garcia"
    )

    story = []
    def H1(txt): return Paragraph(txt, MyH1)
    def H2(txt): return Paragraph(txt, MyH2)
    def H3(txt): return Paragraph(txt, MyH3)
    def P(txt):  return Paragraph(txt, MyJustify)
    def Pn(txt): return Paragraph(txt, MyNormal)
    def Bu(txt): return Paragraph(f"&#8226; {txt}", MyBullet)
    def SP(n=6): return Spacer(1, n)

    # =========================================================
    # TITULO SECCION
    # =========================================================
    story.append(SP(4))
    story.append(H1("4. Diseno del Proyecto"))
    story.append(HRFlowable(width=USABLE_W, thickness=2, color=C_ORANGE, spaceAfter=10))
    story.append(P(
        "Este capitulo describe el diseno completo del asistente conversacional Thermomix-Alexa: "
        "arquitectura de componentes, ciclo de vida del desarrollo, gestion de riesgos, recursos "
        "empleados, plan de evaluacion y documentacion generada. El sistema integra tecnologias de "
        "voz (Amazon Alexa), computo en la nube (AWS Lambda), tunelado seguro (ngrok), procesamiento "
        "NLP (FastAPI/Python) y persistencia relacional (PostgreSQL con extension pg_trgm)."
    ))

    # =========================================================
    # 4.1 DEFINICION DE LA SOLUCION
    # =========================================================
    story.append(SP(8))
    story.append(H2("4.1 Definicion de la solucion"))
    story.append(P(
        "El proyecto se clasifica como un desarrollo de software con componente de base de datos e "
        "implantacion en infraestructura hibrida (local + cloud). No se trata de un proyecto de "
        "investigacion pura ni de un estudio empirico, sino de la construccion de un prototipo "
        "funcional end-to-end con validacion experimental."
    ))
    story.append(H3("a) Tipo de proyecto"))
    data_tipo = [
        ["Dimension", "Clasificacion", "Justificacion"],
        ["Naturaleza", "Desarrollo SW + BD", "Nuevo sistema, no adaptacion de uno existente"],
        ["Ambito", "Implantacion hibrida", "Capa local (FastAPI/Postgres) + cloud (Lambda/Alexa)"],
        ["Metodologia", "Iterativa-incremental", "Sprints de 1-2 semanas con demo al final"],
        ["Validacion", "Experimental", "Casos de prueba CP-01 a CP-10, KPIs de latencia"],
    ]
    story.append(SP(4))
    story.append(make_table(data_tipo, [4.5*cm, 4.5*cm, 8.5*cm]))
    story.append(SP(8))

    story.append(H3("b) Descripcion del pipeline"))
    story.append(P(
        "La interaccion sigue un pipeline lineal de cinco saltos. El usuario pronuncia una frase "
        "como 'Alexa, dile a Thermomix que tengo tomates y queso'. Alexa captura el audio, "
        "lo convierte en texto mediante ASR y lo envia a la Lambda de Node.js. La Lambda reenvía "
        "la peticion a traves del tunel ngrok al servidor FastAPI local. FastAPI ejecuta el motor "
        "de matching contra PostgreSQL y devuelve las recetas candidatas. En caso de guardado, "
        "FastAPI se autentica adicionalmente contra la API de Cookidoo."
    ))
    story.append(SP(8))
    story.append(fig_arquitectura())
    story.append(SP(4))
    story.append(Paragraph("Figura 1. Arquitectura de componentes del sistema Thermomix-Alexa.", MyCaption))
    story.append(SP(4))

    story.append(H3("c) Justificacion de tecnologias"))
    tech_data = [
        ["Componente", "Tecnologia elegida", "Alternativas consideradas", "Razon de eleccion"],
        ["Asistente de voz", "Amazon Alexa / AVS", "Google Assistant, Apple Siri", "SDK maduro, sin coste para prototipo"],
        ["Backend serverless", "AWS Lambda Node.js 20.x", "Google Cloud Functions", "Ecosistema Alexa nativo"],
        ["Servidor NLP", "FastAPI Python 3.14", "Flask, Django REST", "ASGI async, tipado, rendimiento"],
        ["Base de datos", "PostgreSQL 16 + pg_trgm", "SQLite, MongoDB", "Full-text fuzzy matching nativo"],
        ["Tunelado", "ngrok (subdominio fijo)", "localtunnel, Cloudflare Tunnel", "URL estable sin DNS propio"],
        ["ORM/Driver", "psycopg[binary]", "asyncpg, SQLAlchemy", "Compatible Python 3.14 + async"],
    ]
    story.append(make_table(tech_data, [3.2*cm, 3.8*cm, 4.5*cm, 6.0*cm]))

    # =========================================================
    # 4.2 FASES Y CICLO DE VIDA
    # =========================================================
    story.append(SP(12))
    story.append(H2("4.2 Fases y ciclo de vida del desarrollo"))
    story.append(P(
        "El desarrollo se estructuro en tres fases principales: Diseno, Implementacion y Pruebas. "
        "Cada fase se descompone en actividades, entregables y duracion estimada. Se adopto un "
        "modelo iterativo-incremental que permitio incorporar retroalimentacion de cada sprint "
        "antes de avanzar a la siguiente fase."
    ))

    story.append(H3("Fase 1 — Diseno"))
    diseno_data = [
        ["Actividad", "Entregable", "Duracion"],
        ["Analisis de requisitos de voz y Cookidoo", "Documento de requisitos RF/RNF", "1 semana"],
        ["Diseno del esquema de BD (schema.sql)", "Modelo E/R + FNBC demostrado", "1 semana"],
        ["Diseno del motor de matching por tiers", "Especificacion SQL tiers 1.0/0.6/0.3", "3 dias"],
        ["Diseno de la arquitectura de componentes", "Figura 1 (este documento)", "2 dias"],
        ["Diseno del modelo de voz Alexa (intents/slots)", "JSON modelo Alexa", "2 dias"],
    ]
    story.append(make_table(diseno_data, [7.5*cm, 7.5*cm, 2.5*cm]))
    story.append(SP(8))

    story.append(H3("Fase 2 — Implementacion"))
    impl_data = [
        ["Actividad", "Modulo principal", "Duracion"],
        ["Ingesta de recetas Cookidoo (ingest.py)", "ingest.py + scraping API", "2 semanas"],
        ["Normalizacion de ingredientes (normalize.py)", "normalize.py", "1 semana"],
        ["Motor de matching SQL + pg_trgm (match_engine.py)", "match_engine.py", "1 semana"],
        ["Servidor FastAPI con endpoints /match*", "alexa_server.py", "1 semana"],
        ["Lambda Node.js + Alexa Skill", "index.js (Lambda)", "1 semana"],
        ["Integracion Cookidoo login + guardado", "test_cookidoo_add.py", "4 dias"],
        ["Pipeline nocturno de ingesta (ingest_nocturno.bat)", "wrapper .bat", "2 dias"],
    ]
    story.append(make_table(impl_data, [8.0*cm, 5.0*cm, 2.5*cm]))
    story.append(SP(8))

    story.append(H3("Fase 3 — Pruebas y validacion"))
    pruebas_data = [
        ["Tipo de prueba", "Herramienta/metodo", "Casos"],
        ["Pruebas unitarias normalize.py", "pytest + assert directo", "18 casos de normalizacion"],
        ["Pruebas integracion match_engine.py", "pytest + BD real", "CP-01 a CP-06"],
        ["Pruebas sistema end-to-end", "curl / Postman contra ngrok", "CP-07 a CP-09"],
        ["Prueba Cookidoo real", "test_cookidoo_add.py", "CP-10"],
        ["Prueba de regresion ingesta", "ingest.py --skip-existing", "Verificacion lotes nocturnos"],
    ]
    story.append(make_table(pruebas_data, [5.5*cm, 6.0*cm, 6.0*cm]))

    # =========================================================
    # 4.3 ACTIVIDADES CRITICAS
    # =========================================================
    story.append(PageBreak())
    story.append(H2("4.3 Actividades criticas"))
    story.append(P(
        "Durante el desarrollo se identificaron seis actividades de riesgo tecnico elevado o medio. "
        "Cada una requirio investigacion especifica y solucion documentada en el Diario TFG."
    ))
    criticas_data = [
        ["ID", "Actividad critica", "Nivel", "Solucion adoptada"],
        ["AC-01", "Incompatibilidad asyncpg / Python 3.14", "ALTO",
         "Sustitucion por psycopg[binary] + WindowsSelectorEventLoopPolicy"],
        ["AC-02", "Conflicto de puerto 5432 con Postgres nativo Windows", "ALTO",
         "Contenedor Docker mapeado al puerto 5433"],
        ["AC-03", "URL ngrok cambia en cada reinicio", "MEDIO",
         "Subdominio reservado underdone-snide-onstage.ngrok-free.dev"],
        ["AC-04", "Recetas en idioma no espanol (PT, RO, DE, ...)", "MEDIO",
         "Filtro language=='es' en ingesta + VARIETY_QUERIES hispano-especificas"],
        ["AC-05", "Rate-limiting API Cookidoo en ingesta larga", "ALTO",
         "Backoff exponencial, re-login automatico ante 401, commits por lotes con SAVEPOINT"],
        ["AC-06", "Errores ASR de Alexa en nombres de ingredientes", "MEDIO",
         "pg_trgm similarity >= 0.55 como fallback, greedy n-gram matching en backend"],
    ]
    story.append(make_table(criticas_data, [1.2*cm, 5.5*cm, 1.6*cm, 9.2*cm]))

    # =========================================================
    # 4.4 GESTION DE RIESGOS
    # =========================================================
    story.append(SP(12))
    story.append(H2("4.4 Gestion de riesgos"))
    story.append(P(
        "Se identificaron cuatro riesgos de seguridad y privacidad, cada uno con medida de mitigacion "
        "concreta. La estrategia de seguridad se basa en 'minimo privilegio' tanto para AWS IAM como "
        "para las credenciales de Cookidoo."
    ))
    riesgos_data = [
        ["ID", "Riesgo", "Prob.", "Impacto", "Mitigacion"],
        ["R-01", "Exposicion de credenciales Cookidoo", "Media", "Critico",
         "Variables en .env (gitignore), nunca hardcodeadas"],
        ["R-02", "Intercepccion de trafico ngrok", "Baja", "Alto",
         "HTTPS end-to-end; ngrok termina TLS antes del backend"],
        ["R-03", "Permisos excesivos Lambda IAM", "Baja", "Medio",
         "Rol IAM minimo (solo CloudWatch Logs)"],
        ["R-04", "Huerfanos en BD por ingesta fallida", "Media", "Medio",
         "SAVEPOINT por lote; FK con ON DELETE CASCADE"],
    ]
    story.append(make_table(riesgos_data, [1.2*cm, 4.8*cm, 1.5*cm, 1.8*cm, 8.2*cm]))

    # =========================================================
    # 4.5 RECURSOS HW Y SW
    # =========================================================
    story.append(SP(12))
    story.append(H2("4.5 Recursos hardware y software"))

    story.append(H3("Hardware"))
    hw_data = [
        ["Recurso", "Especificacion", "Uso en el proyecto"],
        ["Ordenador de desarrollo", "Windows 11 Home, i7-12700H, 32 GB RAM, 1 TB SSD",
         "Desarrollo, ejecucion FastAPI/Postgres, ingesta nocturna"],
        ["Amazon Echo Dot (4th gen)", "Alexa integrada, Wi-Fi 2.4/5 GHz",
         "Pruebas de voz end-to-end"],
        ["Router domestico", "FTTH 600 Mbps simetrico",
         "Conectividad ngrok <-> Internet"],
    ]
    story.append(make_table(hw_data, [4.0*cm, 6.5*cm, 7.0*cm]))
    story.append(SP(8))

    story.append(H3("Software — Backend y BD"))
    sw_back_data = [
        ["Software", "Version", "Licencia", "Rol"],
        ["Python", "3.14.0a7", "PSF", "Lenguaje backend"],
        ["FastAPI", "0.115.x", "MIT", "Framework REST async"],
        ["psycopg[binary]", "3.2.x", "LGPL", "Driver PostgreSQL"],
        ["PostgreSQL", "16.x (Alpine)", "PostgreSQL", "BD relacional + pg_trgm"],
        ["Docker Desktop", "27.x", "Apache 2", "Contenedor Postgres"],
        ["ngrok", "3.x", "Comercial (free tier)", "Tunel HTTPS"],
        ["reportlab", "4.4.x", "BSD", "Generacion PDF TFG"],
    ]
    story.append(make_table(sw_back_data, [3.8*cm, 2.5*cm, 3.0*cm, 8.2*cm]))
    story.append(SP(8))

    story.append(H3("Software — Voz e infraestructura"))
    sw_voz_data = [
        ["Software", "Version", "Licencia", "Rol"],
        ["AWS Lambda (Node.js 20.x)", "runtime managed", "Propietario AWS", "Funcion serverless Alexa"],
        ["Alexa Skills Kit SDK", "2.x", "Apache 2", "SDK integracion Alexa"],
        ["Amazon Alexa (AVS)", "cloud managed", "Propietario Amazon", "Procesado ASR + NLU"],
    ]
    story.append(make_table(sw_voz_data, [4.8*cm, 2.5*cm, 3.0*cm, 7.2*cm]))
    story.append(SP(8))

    story.append(H3("Recursos humanos"))
    rrhh_data = [
        ["Rol", "Responsabilidades", "Dedicacion"],
        ["Desarrollador / Investigador", "Diseno, implementacion, pruebas, documentacion", "Tiempo completo (~600 h)"],
        ["Tutor academico", "Supervision tecnica y academica, revision TFG", "Reunion semanal (~30 h total)"],
    ]
    story.append(make_table(rrhh_data, [4.5*cm, 9.0*cm, 4.0*cm]))

    # =========================================================
    # 4.6 EVALUACION
    # =========================================================
    story.append(PageBreak())
    story.append(H2("4.6 Evaluacion — Casos de prueba e indicadores KPI"))

    story.append(H3("Casos de prueba funcionales"))
    cp_data = [
        ["ID", "Descripcion", "Entrada", "Resultado esperado", "Estado"],
        ["CP-01", "Matching exacto", "tomates, queso", "Recetas con score 1.0", "PASS"],
        ["CP-02", "Matching variante", "aguacate (=palta)", "Score 0.6 via variant_of", "PASS"],
        ["CP-03", "Matching derivado", "pure de tomate", "Score 0.3 via derived_from", "PASS"],
        ["CP-04", "Fallback pg_trgm", "tomte (typo ASR)", "similarity>=0.55", "PASS"],
        ["CP-05", "Ingrediente no encontrado", "zarpastrillo", "Entrada en not_found", "PASS"],
        ["CP-06", "Multi-ingrediente", "huevos, leche, harina", "Interseccion tiers", "PASS"],
        ["CP-07", "End-to-end /match-text", "POST JSON texto libre", "HTTP 200 + recetas", "PASS"],
        ["CP-08", "Latencia /match-text", "10 peticiones consecutivas", "p50 < 200 ms", "PASS"],
        ["CP-09", "End-to-end guardado", "POST /match-and-save-text", "Receta en Cookidoo", "PASS"],
        ["CP-10", "Login Cookidoo cacheado", "2a peticion guardado", "< 800 ms total", "PASS"],
    ]
    story.append(make_table(cp_data, [1.3*cm, 3.8*cm, 3.5*cm, 4.8*cm, 1.8*cm]))
    story.append(SP(10))

    story.append(H3("Indicadores KPI del sistema en produccion"))
    kpi_data = [
        ["KPI", "Valor medido", "Objetivo", "Estado"],
        ["Latencia /match-text (p50)", "~165 ms", "< 300 ms", "OK"],
        ["Latencia /match-and-save-text (p50)", "~700 ms", "< 1500 ms", "OK"],
        ["Recetas en BD", "2639", "> 2000", "OK"],
        ["Ingredientes canonicos", "1652", "> 1000", "OK"],
        ["Edges semanticos", "28 (variant_of/derived_from)", "> 20", "OK"],
        ["Recetas en espanol (ratio)", "> 95%", "> 90%", "OK"],
        ["Huerfanos en BD", "0", "0", "OK"],
        ["Uptime ngrok subdominio fijo", "Continuo en sesion", "Sin cambio de URL", "OK"],
    ]
    story.append(make_table(kpi_data, [6.0*cm, 3.5*cm, 3.0*cm, 2.0*cm]))

    # =========================================================
    # 4.7 DOCUMENTACION
    # =========================================================
    story.append(PageBreak())
    story.append(H2("4.7 Documentacion del proyecto"))

    story.append(H3("Tabla de documentos generados"))
    docs_data = [
        ["Documento", "Contenido", "Formato"],
        ["DIARIO_TFG.md", "Bitacora tecnica completa (decisiones, problemas, soluciones)", "Markdown"],
        ["encender.md", "Guia operativa de arranque del sistema completo", "Markdown"],
        ["migracion.md", "Plan de migracion a AWS completo", "Markdown"],
        ["schema.sql", "Esquema relacional con restricciones y extensiones", "SQL"],
        ["migrate_001.sql", "Script de migracion incremental", "SQL"],
        ["edges_seed.sql", "Seed de relaciones semanticas entre ingredientes", "SQL"],
        ["alexa_server.py", "Servidor FastAPI: docstring con todos los endpoints", "Python"],
        ["Documentacion_TFG.pdf", "Version presentable para tribunal", "PDF"],
        ["Seccion4_V1_Academica.pdf", "Seccion 4 completa con diagramas (este documento)", "PDF"],
    ]
    story.append(make_table(docs_data, [4.5*cm, 9.0*cm, 2.5*cm]))
    story.append(SP(10))

    story.append(H3("a) Componentes del sistema"))
    story.append(P(
        "El sistema se compone de seis modulos principales: (1) <b>alexa_server.py</b> — servidor "
        "FastAPI que expone los endpoints /match, /match-text, /match-and-save-text y /health; "
        "(2) <b>match_engine.py</b> — SQL de matching por tiers con fallback pg_trgm; "
        "(3) <b>normalize.py</b> — canonicalizacion determinista de ingredientes con listas "
        "explicitas de compounds preservados; (4) <b>ingest.py</b> — pipeline de ingesta en "
        "tres fases (descubrir IDs, descargar detalles, persistir); (5) <b>schema.sql</b> — "
        "esquema relacional con cuatro tablas; (6) <b>Lambda index.js</b> — funcion serverless "
        "Node.js que actua de intermediaria entre Alexa y el backend FastAPI."
    ))
    story.append(SP(8))

    story.append(H3("b) Diagrama de despliegue UML"))
    story.append(fig_despliegue())
    story.append(SP(4))
    story.append(Paragraph("Figura 3. Diagrama de despliegue UML: nodos, componentes y conexiones.", MyCaption))
    story.append(SP(8))

    story.append(H3("c) Endpoints REST y modelo Alexa"))
    endpoints_data = [
        ["Endpoint", "Metodo", "Parametros", "Descripcion"],
        ["/health", "GET", "—", "Estado del servidor y conexion BD"],
        ["/match", "POST", "ingredients: list[str]", "Matching por lista de ingredientes"],
        ["/match-text", "POST", "text: str", "Tokenizacion + matching desde texto libre"],
        ["/match-and-save-text", "POST", "text: str, collection: str", "Match + guardado en Cookidoo"],
    ]
    story.append(make_table(endpoints_data, [4.0*cm, 2.0*cm, 4.5*cm, 7.0*cm]))
    story.append(SP(6))
    story.append(P(
        "El modelo de Alexa define un unico intent principal <b>ConsultarRecetasIntent</b> con "
        "un slot de tipo <b>AMAZON.SearchQuery</b> que captura la frase libre del usuario. "
        "La tokenizacion y el greedy n-gram matching se realizan en el backend, no en la Lambda, "
        "para mantener la BD como unica fuente de verdad de vocabulario."
    ))
    story.append(SP(8))

    story.append(H3("d) Modelo E/R y normalizacion (FNBC)"))
    story.append(fig_er())
    story.append(SP(4))
    story.append(Paragraph("Figura 2. Diagrama Entidad-Relacion de la base de datos PostgreSQL.", MyCaption))
    story.append(SP(6))

    fnbc_data = [
        ["Tabla", "Clave primaria", "Dependencias funcionales", "FNBC?"],
        ["recipes", "id", "id -> cookidoo_id, title, url, language", "Si"],
        ["ingredients", "id", "id -> canonical_name, normalized", "Si"],
        ["recipe_ingredients", "(recipe_id, ingredient_id)", "PK -> raw_text, quantity", "Si"],
        ["ingredient_edges", "id", "id -> from_id, to_id, edge_type, weight", "Si"],
    ]
    story.append(make_table(fnbc_data, [3.8*cm, 4.0*cm, 7.5*cm, 1.7*cm]))
    story.append(SP(8))

    story.append(H3("e) Guia de despliegue"))
    steps = [
        "1. Iniciar Docker Desktop y levantar el contenedor Postgres: <font face='Courier' size='9'>docker-compose up -d</font>",
        "2. Activar el entorno virtual Python y arrancar el servidor: <font face='Courier' size='9'>uvicorn alexa_server:app --reload --port 8000</font>",
        "3. Abrir tunel ngrok con subdominio reservado: <font face='Courier' size='9'>ngrok http --url=underdone-snide-onstage.ngrok-free.dev 8000</font>",
        "4. Verificar que la Lambda apunta a la URL ngrok correcta en la variable de entorno <font face='Courier' size='9'>BACKEND_URL</font>.",
        "5. Comprobar el endpoint /health via curl o navegador antes de la demo.",
        "6. Para ingesta nocturna: ejecutar <font face='Courier' size='9'>ingest_nocturno.bat</font> con la sesion de Cookidoo activa.",
    ]
    for s in steps:
        story.append(Bu(s))
    story.append(SP(8))

    story.append(H3("f) Diagrama de casos de uso y tabla CU"))
    story.append(fig_casos_uso())
    story.append(SP(4))
    story.append(Paragraph("Figura 4. Diagrama de casos de uso UML del sistema.", MyCaption))
    story.append(SP(6))

    cu_data = [
        ["ID", "Caso de uso", "Actor", "Precondicion", "Postcondicion"],
        ["CU-01", "Consultar recetas por ingredientes",
         "Usuario", "Alexa activa, backend running", "Lista de recetas devuelta por voz"],
        ["CU-02", "Guardar receta en Cookidoo",
         "Usuario", "CU-01 completado", "Receta anyadida a coleccion Cookidoo"],
        ["CU-03", "Busqueda por texto libre",
         "Usuario", "Backend running", "Recetas coincidentes devueltas en JSON"],
        ["CU-04", "Login automatico Cookidoo",
         "Cookidoo API", "Credenciales en .env validas", "Token de sesion cacheado en memoria"],
    ]
    story.append(make_table(cu_data, [1.3*cm, 4.5*cm, 2.2*cm, 4.0*cm, 5.5*cm]))
    story.append(SP(8))

    story.append(H3("g) Pruebas: unitarias, integracion, sistema y Cookidoo"))
    story.append(P(
        "La estrategia de pruebas sigue una piramide clasica: pruebas unitarias en la base "
        "(normalize.py), pruebas de integracion en el nivel medio (match_engine.py contra BD real), "
        "y pruebas de sistema end-to-end en el vertice (curl / Echo Dot real)."
    ))
    errors_data = [
        ["Error / Anomalia detectada", "Nivel", "Correccion aplicada"],
        ["asyncpg incompatible Python 3.14", "Sistema", "Sustituido por psycopg[binary]"],
        ["Recetas en PT/RO/DE en BD", "Integracion", "Filtro language=='es' + VARIETY_QUERIES"],
        ["Typos ASR: 'tomte' en lugar de 'tomate'", "Sistema", "pg_trgm fallback similarity 0.55"],
        ["Rate-limit 429 Cookidoo en ingesta", "Integracion", "Backoff exponencial + re-login 401"],
        ["Puerto 5432 ocupado por Postgres nativo", "Sistema", "Contenedor mapeado a 5433"],
        ["Ingredientes duplicados por normalizacion", "Unitario", "Canonicalizacion determinista"],
    ]
    story.append(make_table(errors_data, [7.5*cm, 2.5*cm, 7.5*cm]))
    story.append(SP(8))

    story.append(H3("h) Tabla de herramientas SW y HW completa"))
    tools_data = [
        ["Herramienta", "Tipo", "Version", "Proposito en el proyecto"],
        ["Python", "SW Lenguaje", "3.14.0a7", "Backend NLP, ingesta, normalizacion"],
        ["FastAPI + Uvicorn", "SW Framework", "0.115.x", "API REST async ASGI"],
        ["PostgreSQL", "SW BD", "16.x", "Almacenamiento relacional + pg_trgm"],
        ["Docker Desktop", "SW Infraestructura", "27.x", "Contenedor Postgres aislado"],
        ["psycopg[binary]", "SW Driver BD", "3.2.x", "Interfaz Python-Postgres async"],
        ["ngrok", "SW Tunelado", "3.x", "Exposicion HTTPS del servidor local"],
        ["AWS Lambda", "Cloud Compute", "Node.js 20.x", "Funcion serverless Alexa"],
        ["Alexa Skills Kit", "Cloud Voz", "2.x SDK", "NLU, ASR, gestion de sesion"],
        ["Amazon Echo Dot", "HW Voz", "4th gen", "Interfaz de voz de usuario"],
        ["VS Code", "SW IDE", "1.9x", "Desarrollo, depuracion, Git"],
        ["Git / GitHub", "SW Control version", "2.4x", "Repositorio y control de cambios"],
        ["reportlab", "SW PDF", "4.4.x", "Generacion de documentacion PDF"],
        ["curl / Postman", "SW Testing", "multiple", "Pruebas de endpoints REST"],
        ["pytest", "SW Testing", "8.x", "Pruebas unitarias e integracion"],
    ]
    story.append(make_table(tools_data, [4.2*cm, 2.8*cm, 2.5*cm, 8.0*cm]))

    # =========================================================
    # BUILD
    # =========================================================
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"PDF generado: {output_path}")

# ---------------------------------------------------------------------------
if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Seccion4_V1_Academica.pdf")
    build_pdf(out)
