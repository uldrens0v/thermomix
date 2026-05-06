"""
gen_v2_moderna.py
Genera Seccion4_V2_Moderna.pdf — Seccion 4 (Diseno del Proyecto) del TFG Thermomix-Alexa.
Estilo visual moderno con reportlab.
"""

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm, mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable
)
from reportlab.platypus.flowables import Flowable
from reportlab.graphics.shapes import (
    Drawing, Rect, String, Line, Circle, Polygon,
    Group, PolyLine
)
from reportlab.graphics import renderPDF

# ---------------------------------------------------------------------------
# PALETA DE COLORES
# ---------------------------------------------------------------------------
TEAL      = colors.HexColor('#00695c')
TEAL_LIGHT= colors.HexColor('#e0f2f1')
AMBER     = colors.HexColor('#ff8f00')
AMBER_LIGHT = colors.HexColor('#fff8e1')
GREEN_BG  = colors.HexColor('#e8f5e9')
CORAL     = colors.HexColor('#ef5350')
INDIGO    = colors.HexColor('#3949ab')
INDIGO_LIGHT = colors.HexColor('#e8eaf6')
PURPLE    = colors.HexColor('#6a1b9a')
SECTION_BG= colors.HexColor('#f1f8f5')
WHITE     = colors.white
BLACK     = colors.black
GRAY_LIGHT= colors.HexColor('#eeeeee')
GRAY      = colors.HexColor('#9e9e9e')
GRAY_DARK = colors.HexColor('#424242')

PAGE_W, PAGE_H = A4
MARGIN = 2.0 * cm
CONTENT_W = PAGE_W - 2 * MARGIN

# ---------------------------------------------------------------------------
# ESTILOS
# ---------------------------------------------------------------------------
BASE = getSampleStyleSheet()

def make_style(name, **kwargs):
    return ParagraphStyle(name, **kwargs)

V2Normal = make_style('V2Normal', fontName='Helvetica', fontSize=10,
                      leading=14, textColor=GRAY_DARK, spaceAfter=4)

V2H1 = make_style('V2H1', fontName='Helvetica-Bold', fontSize=14,
                  leading=18, textColor=WHITE, spaceAfter=6)

V2H2 = make_style('V2H2', fontName='Helvetica-Bold', fontSize=12,
                  leading=16, textColor=TEAL, spaceAfter=4, spaceBefore=10,
                  leftIndent=12)

V2H3 = make_style('V2H3', fontName='Helvetica-Bold', fontSize=10.5,
                  leading=14, textColor=AMBER, spaceAfter=3, spaceBefore=6)

V2Body = make_style('V2Body', fontName='Helvetica', fontSize=10,
                    leading=14, textColor=GRAY_DARK, spaceAfter=4,
                    leftIndent=0, justifyBreaks=0, alignment=TA_JUSTIFY)

V2Bullet = make_style('V2Bullet', fontName='Helvetica', fontSize=10,
                      leading=14, textColor=GRAY_DARK, spaceAfter=2,
                      leftIndent=18, firstLineIndent=-12)

V2Italic = make_style('V2Italic', fontName='Helvetica-Oblique', fontSize=10,
                      leading=14, textColor=GRAY, spaceAfter=4, alignment=TA_CENTER)

V2Caption = make_style('V2Caption', fontName='Helvetica-Oblique', fontSize=9,
                       leading=12, textColor=GRAY, spaceAfter=6, alignment=TA_CENTER)

V2TableHeader = make_style('V2TableHeader', fontName='Helvetica-Bold', fontSize=9,
                           leading=12, textColor=WHITE)

V2TableCell = make_style('V2TableCell', fontName='Helvetica', fontSize=9,
                         leading=12, textColor=GRAY_DARK)

V2TableCellBold = make_style('V2TableCellBold', fontName='Helvetica-Bold', fontSize=9,
                             leading=12, textColor=GRAY_DARK)

V2Code = make_style('V2Code', fontName='Courier', fontSize=8.5,
                    leading=12, textColor=INDIGO, spaceAfter=4,
                    backColor=INDIGO_LIGHT, leftIndent=8)

# ---------------------------------------------------------------------------
# FLOWABLES PERSONALIZADOS
# ---------------------------------------------------------------------------

class H1Block(Flowable):
    """Titulo H1 con fondo teal, punto ambar decorativo."""
    def __init__(self, text, width=CONTENT_W):
        super().__init__()
        self.text = text
        self._w = width
        self._h = 28

    def wrap(self, availWidth, availHeight):
        return (self._w, self._h)

    def draw(self):
        c = self.canv
        # Fondo teal
        c.setFillColor(TEAL)
        c.rect(0, 0, self._w, self._h, fill=1, stroke=0)
        # Punto ambar
        c.setFillColor(AMBER)
        c.circle(self._w - 14, self._h / 2, 7, fill=1, stroke=0)
        # Texto
        c.setFillColor(WHITE)
        c.setFont('Helvetica-Bold', 13)
        c.drawString(10, 8, self.text)


class H2Block(Flowable):
    """Titulo H2 con borde izquierdo ambar."""
    def __init__(self, text, width=CONTENT_W):
        super().__init__()
        self.text = text
        self._w = width
        self._h = 20

    def wrap(self, availWidth, availHeight):
        return (self._w, self._h)

    def draw(self):
        c = self.canv
        # Borde izquierdo ambar
        c.setFillColor(AMBER)
        c.rect(0, 0, 4, self._h, fill=1, stroke=0)
        # Texto teal
        c.setFillColor(TEAL)
        c.setFont('Helvetica-Bold', 11.5)
        c.drawString(10, 5, self.text)


class SectionBg(Flowable):
    """Rectangulo de fondo claro para el bloque de seccion."""
    def __init__(self, height, width=CONTENT_W, color=SECTION_BG):
        super().__init__()
        self._w = width
        self._h = height
        self._color = color

    def wrap(self, availWidth, availHeight):
        return (self._w, self._h)

    def draw(self):
        c = self.canv
        c.setFillColor(self._color)
        c.setStrokeColor(colors.HexColor('#c8e6c9'))
        c.roundRect(0, 0, self._w, self._h, 6, fill=1, stroke=1)


class MetricCard(Flowable):
    """Tarjeta metrica con numero grande centrado."""
    def __init__(self, value, label, color=TEAL, width=None):
        super().__init__()
        self._value = value
        self._label = label
        self._color = color
        self._w = width or 90
        self._h = 52

    def wrap(self, availWidth, availHeight):
        return (self._w, self._h)

    def draw(self):
        c = self.canv
        # Sombra
        c.setFillColor(colors.HexColor('#cccccc'))
        c.roundRect(2, -2, self._w - 2, self._h - 2, 5, fill=1, stroke=0)
        # Fondo color
        c.setFillColor(self._color)
        c.roundRect(0, 0, self._w - 2, self._h - 2, 5, fill=1, stroke=0)
        # Valor
        c.setFillColor(WHITE)
        c.setFont('Helvetica-Bold', 16)
        c.drawCentredString((self._w - 2) / 2, 26, self._value)
        # Label
        c.setFont('Helvetica', 7.5)
        c.drawCentredString((self._w - 2) / 2, 10, self._label)


class BulletItem(Flowable):
    """Bullet circular de color con texto."""
    def __init__(self, text, color=TEAL, width=CONTENT_W, indent=0):
        super().__init__()
        self.text = text
        self._color = color
        self._w = width
        self._indent = indent
        self._h = 16

    def wrap(self, availWidth, availHeight):
        return (self._w, self._h)

    def draw(self):
        c = self.canv
        x = self._indent
        # Circulo relleno
        c.setFillColor(self._color)
        c.circle(x + 5, 7, 4, fill=1, stroke=0)
        # Texto
        c.setFillColor(GRAY_DARK)
        c.setFont('Helvetica', 9.5)
        c.drawString(x + 14, 4, self.text)


# ---------------------------------------------------------------------------
# DIAGRAMAS
# ---------------------------------------------------------------------------

def fig1_arquitectura():
    """Diagrama de flujo vertical de la arquitectura."""
    W, H = CONTENT_W, 300
    d = Drawing(W, H)

    # Fondo suave
    d.add(Rect(0, 0, W, H, fillColor=colors.HexColor('#fafafa'),
               strokeColor=GRAY_LIGHT, strokeWidth=0.5))

    # Colores de nodos (de abajo hacia arriba en pantalla = de arriba a abajo logico)
    node_colors = [
        colors.HexColor('#00897b'),  # Alexa
        colors.HexColor('#0277bd'),  # Lambda
        colors.HexColor('#283593'),  # ngrok
        colors.HexColor('#4527a0'),  # FastAPI
        colors.HexColor('#6a1b9a'),  # PostgreSQL
    ]
    labels = ['Alexa Skill\n(Voz)', 'AWS Lambda\n(Node.js)', 'Tunel ngrok\n(HTTPS)', 'FastAPI\n(Python)', 'PostgreSQL\n(Docker)']
    arrows = ['HTTPS JSON', 'HTTP/ngrok', 'HTTP local', 'psycopg SQL']

    box_w, box_h = 130, 32
    cx = W / 2
    # Posiciones Y de cada caja (de arriba a abajo)
    gap = 48
    total_nodes = len(labels)
    start_y = H - 40
    positions = [start_y - i * gap for i in range(total_nodes)]

    for i, (lbl, col, ypos) in enumerate(zip(labels, node_colors, positions)):
        bx = cx - box_w / 2
        by = ypos - box_h / 2
        # Sombra
        d.add(Rect(bx + 3, by - 3, box_w, box_h,
                   fillColor=colors.HexColor('#cccccc'), strokeColor=None))
        # Caja redondeada (simulada con Rect)
        d.add(Rect(bx, by, box_w, box_h,
                   fillColor=col, strokeColor=WHITE, strokeWidth=1.2))
        # Texto (puede ser multilinia)
        lines = lbl.split('\n')
        if len(lines) == 1:
            d.add(String(cx, ypos - 5, lbl, fontSize=9.5, fillColor=WHITE,
                         fontName='Helvetica-Bold', textAnchor='middle'))
        else:
            d.add(String(cx, ypos, lines[0], fontSize=9.5, fillColor=WHITE,
                         fontName='Helvetica-Bold', textAnchor='middle'))
            d.add(String(cx, ypos - 11, lines[1], fontSize=8, fillColor=colors.HexColor('#b2dfdb'),
                         fontName='Helvetica', textAnchor='middle'))

        # Flecha hacia el siguiente
        if i < len(arrows):
            y_top_next = positions[i + 1] + box_h / 2
            y_bot_curr = ypos - box_h / 2
            mid_y = (y_bot_curr + y_top_next) / 2
            # Linea flecha
            d.add(Line(cx, y_bot_curr, cx, y_top_next,
                       strokeColor=AMBER, strokeWidth=1.5))
            # Punta de flecha (triangulo pequeño)
            tp = y_top_next + 5
            d.add(Polygon([cx - 5, tp, cx + 5, tp, cx, y_top_next],
                          fillColor=AMBER, strokeColor=None))
            # Etiqueta
            d.add(String(cx + 70, mid_y - 4, arrows[i], fontSize=7.5,
                         fillColor=AMBER, fontName='Helvetica-Oblique',
                         textAnchor='start'))

    # Actor usuario (izquierda)
    ux = 30
    uy = positions[0]
    d.add(Circle(ux, uy + 16, 10, fillColor=TEAL, strokeColor=WHITE, strokeWidth=1))
    d.add(String(ux, uy + 2, 'Usuario', fontSize=8, fillColor=TEAL,
                 fontName='Helvetica-Bold', textAnchor='middle'))
    d.add(Line(ux + 10, uy + 16, cx - box_w / 2, positions[0],
               strokeColor=TEAL, strokeWidth=1.2))
    d.add(String((ux + 10 + cx - box_w / 2) / 2, positions[0] + 4, 'Voz',
                 fontSize=7.5, fillColor=TEAL, fontName='Helvetica-Oblique',
                 textAnchor='middle'))

    # Cookidoo API (derecha)
    ry = positions[3]
    rx = W - 28
    d.add(Rect(rx - 38, ry - 14, 76, 28, fillColor=colors.HexColor('#e65100'),
               strokeColor=None))
    d.add(String(rx, ry - 2, 'Cookidoo', fontSize=8, fillColor=WHITE,
                 fontName='Helvetica-Bold', textAnchor='middle'))
    d.add(String(rx, ry - 11, 'API', fontSize=7.5, fillColor=colors.HexColor('#ffccbc'),
                 fontName='Helvetica', textAnchor='middle'))
    d.add(Line(cx + box_w / 2, ry, rx - 38, ry,
               strokeColor=colors.HexColor('#e65100'), strokeWidth=1))

    return d


def fig2_er():
    """E/R estilo cards modernas."""
    W, H = CONTENT_W, 260
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=colors.HexColor('#fafafa'),
               strokeColor=GRAY_LIGHT, strokeWidth=0.5))

    # Entidades
    entities = [
        ('recipes', TEAL, ['id (PK)', 'cookidoo_id', 'title', 'url', 'language'], 30, 160),
        ('ingredients', INDIGO, ['id (PK)', 'name (UNIQUE)', 'canonical'], 180, 160),
        ('recipe_ingredients', colors.HexColor('#00897b'), ['recipe_id (FK)', 'ingredient_id (FK)', 'quantity', 'unit'], 330, 160),
        ('ingredient_edges', colors.HexColor('#4527a0'), ['from_id (FK)', 'to_id (FK)', 'relation', 'weight'], 180, 55),
    ]

    for name, hdr_color, fields, ex, ey in entities:
        cw, ch = 120, 18 + len(fields) * 13
        # Sombra
        d.add(Rect(ex + 3, ey - ch - 3, cw, ch + 18, fillColor=colors.HexColor('#cccccc'),
                   strokeColor=None))
        # Cuerpo
        d.add(Rect(ex, ey - ch, cw, ch, fillColor=WHITE,
                   strokeColor=colors.HexColor('#90a4ae'), strokeWidth=0.8))
        # Cabecera
        d.add(Rect(ex, ey, cw, 18, fillColor=hdr_color, strokeColor=None))
        d.add(String(ex + cw / 2, ey + 5, name, fontSize=8.5, fillColor=WHITE,
                     fontName='Helvetica-Bold', textAnchor='middle'))
        # Campos
        for fi, f in enumerate(fields):
            fy = ey - 12 - fi * 13
            d.add(String(ex + 6, fy, ('▸ ' if 'PK' in f or 'FK' in f else '  ') + f,
                         fontSize=7.5,
                         fillColor=INDIGO if 'PK' in f else (CORAL if 'FK' in f else GRAY_DARK),
                         fontName='Helvetica'))

    # Relaciones con lineas
    # recipes <-> recipe_ingredients
    d.add(Line(150, 169, 330, 169, strokeColor=AMBER, strokeWidth=1.5,
               strokeDashArray=[4, 2]))
    d.add(String(240, 173, '1:N', fontSize=7.5, fillColor=AMBER,
                 fontName='Helvetica-Bold', textAnchor='middle'))

    # ingredients <-> recipe_ingredients
    d.add(Line(300, 169, 330, 169, strokeColor=AMBER, strokeWidth=1.5))

    # ingredients <-> ingredient_edges
    d.add(Line(240, 160, 240, 73, strokeColor=colors.HexColor('#4527a0'),
               strokeWidth=1.2, strokeDashArray=[3, 2]))
    d.add(String(252, 115, 'auto-ref', fontSize=7, fillColor=PURPLE,
                 fontName='Helvetica-Oblique'))

    # Leyenda
    d.add(Rect(4, 4, 90, 36, fillColor=AMBER_LIGHT, strokeColor=AMBER, strokeWidth=0.5))
    d.add(String(8, 30, 'PK = clave primaria', fontSize=6.5, fillColor=GRAY_DARK,
                 fontName='Helvetica'))
    d.add(String(8, 20, 'FK = clave ajena', fontSize=6.5, fillColor=GRAY_DARK,
                 fontName='Helvetica'))
    d.add(String(8, 10, '--- = relacion debil', fontSize=6.5, fillColor=GRAY_DARK,
                 fontName='Helvetica'))

    return d


def fig3_swimlanes():
    """Diagrama de despliegue con swimlanes horizontales."""
    W, H = CONTENT_W, 200
    d = Drawing(W, H)

    lane_h = (H - 20) / 3
    lanes = [
        ('Local (Windows / Docker)', colors.HexColor('#e3f2fd'), colors.HexColor('#1565c0')),
        ('Cloud AWS', colors.HexColor('#fce4ec'), colors.HexColor('#b71c1c')),
        ('Servicios Externos', colors.HexColor('#f3e5f5'), colors.HexColor('#6a1b9a')),
    ]

    comps = {
        'Local (Windows / Docker)': [
            ('PostgreSQL\n:5433', INDIGO, 20, lane_h / 2),
            ('FastAPI\nuvicorn :8000', TEAL, 140, lane_h / 2),
            ('ngrok\ntunnel', colors.HexColor('#00695c'), 260, lane_h / 2),
        ],
        'Cloud AWS': [
            ('Alexa\nSkill', colors.HexColor('#1565c0'), 20, lane_h / 2),
            ('Lambda\nNode.js', colors.HexColor('#e53935'), 140, lane_h / 2),
            ('API Gateway\n(implicit)', colors.HexColor('#b71c1c'), 260, lane_h / 2),
        ],
        'Servicios Externos': [
            ('Cookidoo\ncookidoo.es', colors.HexColor('#e65100'), 20, lane_h / 2),
            ('ngrok\nfree subdomain', colors.HexColor('#4a148c'), 140, lane_h / 2),
        ],
    }

    for i, (lane_name, lane_bg, lane_txt_color) in enumerate(lanes):
        y0 = H - 20 - (i + 1) * lane_h
        # Fondo carril
        d.add(Rect(0, y0, W, lane_h, fillColor=lane_bg,
                   strokeColor=lane_txt_color, strokeWidth=0.8))
        # Label carril
        d.add(String(W - 6, y0 + lane_h / 2 - 4, lane_name,
                     fontSize=7.5, fillColor=lane_txt_color,
                     fontName='Helvetica-Bold', textAnchor='end'))

        if lane_name in comps:
            for (lbl, col, cx, cy) in comps[lane_name]:
                bx, by = cx, y0 + cy - 18
                bw, bh = 105, 36
                d.add(Rect(bx + 2, by - 2, bw, bh, fillColor=colors.HexColor('#aaaaaa'),
                           strokeColor=None))
                d.add(Rect(bx, by, bw, bh, fillColor=col, strokeColor=WHITE, strokeWidth=0.8))
                lines = lbl.split('\n')
                if len(lines) == 1:
                    d.add(String(bx + bw / 2, by + bh / 2 - 5, lbl,
                                 fontSize=8, fillColor=WHITE, fontName='Helvetica-Bold',
                                 textAnchor='middle'))
                else:
                    d.add(String(bx + bw / 2, by + 20, lines[0],
                                 fontSize=8, fillColor=WHITE, fontName='Helvetica-Bold',
                                 textAnchor='middle'))
                    d.add(String(bx + bw / 2, by + 8, lines[1],
                                 fontSize=7, fillColor=colors.HexColor('#eeeeee'),
                                 fontName='Helvetica', textAnchor='middle'))

    # Titulo encabezado
    d.add(Rect(0, H - 20, W, 20, fillColor=TEAL, strokeColor=None))
    d.add(String(W / 2, H - 14, 'Diagrama de Despliegue — Swimlanes',
                 fontSize=9, fillColor=WHITE, fontName='Helvetica-Bold',
                 textAnchor='middle'))

    return d


def fig4_flowchart_uc():
    """Flowchart con rombo de decision para caso de uso."""
    W, H = CONTENT_W, 280
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=colors.HexColor('#fafafa'),
               strokeColor=GRAY_LIGHT, strokeWidth=0.5))

    cx = W / 2

    # Nodos: (label, tipo, color, x_center, y_center)
    # tipo: 'oval', 'rect', 'diamond'
    nodes = [
        ('Usuario dice\ningredientes', 'oval', TEAL, cx, 255),
        ('Alexa captura\nfrase libre', 'rect', colors.HexColor('#1565c0'), cx, 215),
        ('Backend tokeniza\n_greedy_ngram_match', 'rect', INDIGO, cx, 175),
        ('¿Ingredientes\nreconocidos?', 'diamond', AMBER, cx, 133),
        ('Match SQL\npor tiers (1.0/0.6/0.3)', 'rect', TEAL, cx - 85, 93),
        ('pg_trgm\nfallback fuzzy', 'rect', CORAL, cx + 85, 93),
        ('Recetas\ndisponibles', 'oval', colors.HexColor('#2e7d32'), cx, 48),
    ]

    def draw_node(d, label, tipo, col, ncx, ncy):
        w, h = 130, 28
        if tipo == 'oval':
            d.add(Rect(ncx - w / 2 + 2, ncy - h / 2 - 2, w, h,
                       fillColor=colors.HexColor('#aaaaaa'), strokeColor=None))
            d.add(Rect(ncx - w / 2, ncy - h / 2, w, h,
                       fillColor=col, strokeColor=WHITE, strokeWidth=1,
                       rx=14, ry=14))
        elif tipo == 'diamond':
            hw, hh = w / 2 + 10, h / 2 + 6
            pts = [ncx, ncy + hh, ncx + hw, ncy, ncx, ncy - hh, ncx - hw, ncy]
            d.add(Polygon(pts, fillColor=col, strokeColor=WHITE, strokeWidth=1))
        else:
            d.add(Rect(ncx - w / 2 + 2, ncy - h / 2 - 2, w, h,
                       fillColor=colors.HexColor('#aaaaaa'), strokeColor=None))
            d.add(Rect(ncx - w / 2, ncy - h / 2, w, h,
                       fillColor=col, strokeColor=WHITE, strokeWidth=1))

        lines = label.split('\n')
        if len(lines) == 1:
            d.add(String(ncx, ncy - 5, label, fontSize=8, fillColor=WHITE,
                         fontName='Helvetica-Bold', textAnchor='middle'))
        else:
            d.add(String(ncx, ncy + 2, lines[0], fontSize=8, fillColor=WHITE,
                         fontName='Helvetica-Bold', textAnchor='middle'))
            d.add(String(ncx, ncy - 9, lines[1], fontSize=7, fillColor=colors.HexColor('#eeeeee'),
                         fontName='Helvetica', textAnchor='middle'))

    for (lbl, tp, col, nx, ny) in nodes:
        draw_node(d, lbl, tp, col, nx, ny)

    # Flechas
    def arrow(d, x1, y1, x2, y2, label='', color=GRAY_DARK):
        d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.2))
        # Punta
        if y2 < y1:  # flecha hacia abajo
            d.add(Polygon([x2 - 4, y2 + 6, x2 + 4, y2 + 6, x2, y2],
                          fillColor=color, strokeColor=None))
        if label:
            mid_x = (x1 + x2) / 2 + 4
            mid_y = (y1 + y2) / 2
            d.add(String(mid_x, mid_y, label, fontSize=7.5, fillColor=color,
                         fontName='Helvetica-Oblique', textAnchor='start'))

    # Vertical main
    arrow(d, cx, 241, cx, 229)
    arrow(d, cx, 201, cx, 189)
    arrow(d, cx, 161, cx, 148)
    # Desde rombo izquierda (SI)
    d.add(Line(cx - 75, 133, cx - 85, 133, strokeColor=GRAY_DARK, strokeWidth=1.2))
    d.add(Line(cx - 85, 133, cx - 85, 107, strokeColor=GRAY_DARK, strokeWidth=1.2))
    d.add(Polygon([cx - 85 - 4, 107 + 6, cx - 85 + 4, 107 + 6, cx - 85, 107],
                  fillColor=GRAY_DARK, strokeColor=None))
    d.add(String(cx - 140, 138, 'SI', fontSize=8, fillColor=TEAL,
                 fontName='Helvetica-Bold'))
    # Desde rombo derecha (NO)
    d.add(Line(cx + 75, 133, cx + 85, 133, strokeColor=GRAY_DARK, strokeWidth=1.2))
    d.add(Line(cx + 85, 133, cx + 85, 107, strokeColor=GRAY_DARK, strokeWidth=1.2))
    d.add(Polygon([cx + 85 - 4, 107 + 6, cx + 85 + 4, 107 + 6, cx + 85, 107],
                  fillColor=GRAY_DARK, strokeColor=None))
    d.add(String(cx + 90, 138, 'NO', fontSize=8, fillColor=CORAL,
                 fontName='Helvetica-Bold'))
    # Convergencia hacia resultado
    d.add(Line(cx - 85, 79, cx - 85, 62, strokeColor=GRAY_DARK, strokeWidth=1.2))
    d.add(Line(cx - 85, 62, cx, 62, strokeColor=GRAY_DARK, strokeWidth=1.2))
    d.add(Line(cx + 85, 79, cx + 85, 62, strokeColor=GRAY_DARK, strokeWidth=1.2))
    d.add(Line(cx + 85, 62, cx, 62, strokeColor=GRAY_DARK, strokeWidth=1.2))
    d.add(Line(cx, 62, cx, 62, strokeColor=GRAY_DARK, strokeWidth=1.2))
    arrow(d, cx, 62, cx, 62)

    return d


# ---------------------------------------------------------------------------
# CABECERA Y PIE DE PAGINA
# ---------------------------------------------------------------------------

def header_footer(canvas, doc):
    canvas.saveState()
    pw, ph = A4
    # Cabecera
    canvas.setFillColor(TEAL)
    canvas.rect(0, ph - 1.2 * cm, pw, 1.2 * cm, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont('Helvetica-Bold', 10)
    canvas.drawString(MARGIN, ph - 0.82 * cm,
                      'TFG Thermomix-Alexa  |  Seccion 4: Diseno del Proyecto')
    canvas.setFillColor(AMBER)
    canvas.circle(pw - MARGIN / 2, ph - 0.6 * cm, 5, fill=1, stroke=0)
    # Pie
    canvas.setFillColor(TEAL)
    canvas.rect(0, 0, pw, 0.8 * cm, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont('Helvetica', 8)
    canvas.drawString(MARGIN, 0.25 * cm, 'Thermovoz  |  Andrés Carrero Fraile')
    canvas.drawRightString(pw - MARGIN, 0.25 * cm, f'Pagina {doc.page}')
    canvas.restoreState()


# ---------------------------------------------------------------------------
# HELPERS DE CONTENIDO
# ---------------------------------------------------------------------------

def bullet(text, color=TEAL, indent=0):
    return BulletItem(text, color=color, width=CONTENT_W - indent, indent=indent)


def sp(n=4):
    return Spacer(1, n)


def h1(text):
    return H1Block(text)


def h2(text):
    return H2Block(text)


def h3(text):
    return Paragraph(f'<b>{text}</b>', V2H3)


def body(text):
    return Paragraph(text, V2Body)


def italic(text):
    return Paragraph(f'<i>{text}</i>', V2Italic)


def caption(text):
    return Paragraph(text, V2Caption)


def hr():
    return HRFlowable(width=CONTENT_W, color=TEAL_LIGHT, thickness=0.8, spaceAfter=4)


def tabla_simple(header_row, data_rows, col_widths=None):
    if col_widths is None:
        col_widths = [CONTENT_W / len(header_row)] * len(header_row)
    header = [Paragraph(h, V2TableHeader) for h in header_row]
    rows = [[Paragraph(str(c), V2TableCell) for c in row] for row in data_rows]
    all_rows = [header] + rows
    t = Table(all_rows, colWidths=col_widths)
    style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), TEAL),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, GRAY_LIGHT]),
        ('LINEBELOW', (0, 0), (-1, 0), 1.5, TEAL),
        ('LINEBELOW', (0, 1), (-1, -1), 0.4, GRAY_LIGHT),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ])
    t.setStyle(style)
    return t


def tabla_2col(pairs, w1=None, w2=None):
    """Tabla de 2 columnas para casos de prueba."""
    w1 = w1 or CONTENT_W * 0.35
    w2 = w2 or CONTENT_W * 0.65
    rows = [[Paragraph(f'<b>{k}</b>', V2TableCellBold),
             Paragraph(v, V2TableCell)] for k, v in pairs]
    t = Table(rows, colWidths=[w1, w2])
    style = TableStyle([
        ('LINEBELOW', (0, 0), (-1, -1), 0.4, GRAY_LIGHT),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (0, -1), SECTION_BG),
    ])
    t.setStyle(style)
    return t


def kpi_row(metrics):
    """Fila de tarjetas metricas."""
    cards = []
    for (val, lbl, col) in metrics:
        cards.append(MetricCard(val, lbl, color=col, width=int(CONTENT_W / len(metrics)) - 4))
    cards_between = []
    for c in cards:
        cards_between.append(c)
        cards_between.append(Spacer(8, 1))
    t = Table([cards], colWidths=[CONTENT_W / len(metrics)] * len(metrics))
    t.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    return t


# ---------------------------------------------------------------------------
# CONSTRUCCION DEL STORY
# ---------------------------------------------------------------------------

def build_story():
    story = []

    # -----------------------------------------------------------------------
    # PORTADA DE SECCION
    # -----------------------------------------------------------------------
    story.append(sp(30))
    story.append(H1Block('SECCION 4 — DISENO DEL PROYECTO', width=CONTENT_W))
    story.append(sp(6))
    story.append(italic(
        'Asistente conversacional Thermomix-Alexa con integracion Cookidoo'
    ))
    story.append(sp(10))
    story.append(body(
        'Este capitulo describe el diseno completo del sistema: arquitectura, '
        'modelo de datos, flujo de despliegue, casos de uso y evaluacion. '
        'El proyecto implementa un pipeline de voz-a-receta usando tecnologias '
        'open-source y servicios cloud de Amazon Web Services.'
    ))
    story.append(sp(8))

    # KPIs generales
    story.append(h3('Metricas del sistema (snapshot 2026-04-27)'))
    story.append(sp(4))
    story.append(kpi_row([
        ('2639', 'Recetas ES', TEAL),
        ('1652', 'Ingredientes', INDIGO),
        ('30838', 'Enlaces receta-ing.', colors.HexColor('#00897b')),
        ('28', 'Edges semanticos', PURPLE),
        ('10/10', 'Tests OK', colors.HexColor('#2e7d32')),
    ]))
    story.append(sp(10))
    story.append(hr())

    # -----------------------------------------------------------------------
    # 4.1 VISION GENERAL Y REQUISITOS
    # -----------------------------------------------------------------------
    story.append(sp(6))
    story.append(h1('4.1  Vision General y Requisitos'))
    story.append(sp(6))

    story.append(h2('4.1a  Objetivo del sistema'))
    story.append(body(
        'Permitir a un usuario de Thermomix consultar por voz, mediante un dispositivo '
        'Amazon Echo, que recetas oficiales de Cookidoo puede preparar con los ingredientes '
        'que tiene disponibles, y opcionalmente guardarlas en una coleccion de su cuenta.'
    ))
    story.append(sp(4))

    story.append(h2('4.1b  Requisitos funcionales principales'))
    reqs_f = [
        'RF-01: El sistema acepta una lista de ingredientes dictados por voz.',
        'RF-02: Devuelve recetas para las que el usuario tiene al menos todos los ingredientes.',
        'RF-03: Maneja sinonimos y variantes de ingredientes (aguacate/palta, patata/papa).',
        'RF-04: Permite guardar la receta seleccionada en la coleccion "DIETA ANDRES" de Cookidoo.',
        'RF-05: Responde con latencia inferior a 1 segundo en condiciones normales.',
        'RF-06: El vocabulario de ingredientes se gestiona en la BD, no en el modelo de Alexa.',
    ]
    for r in reqs_f:
        story.append(bullet(r, color=TEAL))
    story.append(sp(4))

    story.append(h2('4.1c  Requisitos no funcionales'))
    reqs_nf = [
        'RNF-01: Disponibilidad 24/7 para el modulo de matching (FastAPI + PostgreSQL en Docker).',
        'RNF-02: Seguridad — las credenciales nunca se versionan (.env ignorado en git).',
        'RNF-03: Mantenibilidad — BD como unica fuente de verdad para vocabulario.',
        'RNF-04: Portabilidad — contenedor Docker para Postgres, Python venv para FastAPI.',
        'RNF-05: Escalabilidad — ingesta por lotes con SAVEPOINT, reintentos y re-login 401.',
    ]
    for r in reqs_nf:
        story.append(bullet(r, color=INDIGO))
    story.append(sp(8))
    story.append(hr())

    # -----------------------------------------------------------------------
    # 4.2 ARQUITECTURA GENERAL
    # -----------------------------------------------------------------------
    story.append(sp(6))
    story.append(h1('4.2  Arquitectura General del Sistema'))
    story.append(sp(6))

    story.append(h2('4.2a  Vision de componentes'))
    story.append(body(
        'El sistema sigue una arquitectura de microservicios desacoplados, '
        'con una capa de voz en AWS, un backend local expuesto via tunel seguro '
        'y una base de datos relacional Dockerizada. El flujo de una peticion '
        'completa atraviesa cinco capas distintas.'
    ))
    story.append(sp(6))

    # Figura 1
    story.append(KeepTogether([
        fig1_arquitectura(),
        sp(4),
        caption('Figura 1 — Pipeline completo: Alexa Skill → Lambda → ngrok → FastAPI → PostgreSQL'),
    ]))
    story.append(sp(8))

    story.append(h2('4.2b  Descripcion de cada capa'))
    layers = [
        ('Alexa Skill', 'Interfaz de voz en la nube de Amazon. Captura la frase libre del usuario '
         'mediante el intent SearchIngredients con slot AMAZON.SearchQuery.'),
        ('AWS Lambda (Node.js)', 'Funcion serverless que recibe el evento de Alexa, extrae el slot '
         'y realiza una peticion HTTPS POST al endpoint /match o /match-and-save-text del backend.'),
        ('Tunel ngrok', 'Expone el puerto 8000 del equipo local con HTTPS y subdominio fijo '
         '(underdone-snide-onstage.ngrok-free.dev) para que la URL de Lambda no cambie.'),
        ('FastAPI (Python)', 'Servidor ASGI con uvicorn. Implementa los endpoints de matching, '
         'normaliza ingredientes, ejecuta SQL de matching por tiers y devuelve JSON a Lambda.'),
        ('PostgreSQL :5433', 'BD relacional Dockerizada (puerto 5433 para evitar colision con '
         'Postgres nativo de Windows). Usa extension pg_trgm para similitud fuzzy.'),
    ]
    story.append(tabla_simple(
        ['Capa', 'Descripcion y responsabilidad'],
        layers,
        col_widths=[CONTENT_W * 0.22, CONTENT_W * 0.78]
    ))
    story.append(sp(8))
    story.append(hr())

    # -----------------------------------------------------------------------
    # 4.3 MODELO DE DATOS
    # -----------------------------------------------------------------------
    story.append(sp(6))
    story.append(h1('4.3  Modelo de Datos'))
    story.append(sp(6))

    story.append(h2('4.3a  Diagrama Entidad-Relacion'))
    story.append(body(
        'La base de datos alberga cuatro tablas principales. La tabla central '
        '<i>recipes</i> se vincula a <i>ingredients</i> a traves de la tabla '
        'intermedia <i>recipe_ingredients</i>. Los sinonimos y variantes se '
        'representan como un grafo en <i>ingredient_edges</i>.'
    ))
    story.append(sp(6))

    story.append(KeepTogether([
        fig2_er(),
        sp(4),
        caption('Figura 2 — Diagrama E/R: entidades como cards modernas con relaciones semanticas'),
    ]))
    story.append(sp(6))

    story.append(h2('4.3b  Descripcion de tablas'))
    tables_desc = [
        ('recipes', '2639 filas', 'Recetas de Cookidoo en espanol. Campos: id, cookidoo_id, title, url, language.'),
        ('ingredients', '1652 filas', 'Ingredientes canonicalizados. Constraint UNIQUE en name. Columna canonical para la forma normalizada.'),
        ('recipe_ingredients', '30838 filas', 'Tabla intermedia con quantity y unit. Indice compuesto (recipe_id, ingredient_id).'),
        ('ingredient_edges', '28 filas', 'Grafo de relaciones semanticas: variant_of (peso 0.6) y derived_from (peso 0.3). Permite matching por tiers.'),
        ('not_found', 'log', 'Registro de ingredientes no reconocidos. Nunca se silencian; van aqui para revision.'),
    ]
    story.append(tabla_simple(
        ['Tabla', 'Cardinalidad', 'Descripcion'],
        tables_desc,
        col_widths=[CONTENT_W * 0.20, CONTENT_W * 0.15, CONTENT_W * 0.65]
    ))
    story.append(sp(6))

    story.append(h2('4.3c  Matching por tiers'))
    story.append(body(
        'El motor de busqueda (<i>match_engine.py</i>) implementa un algoritmo de '
        'tres niveles de confianza, con fallback pg_trgm para cubrir errores tipograficos:'
    ))
    tiers = [
        ('Tier 1.0 — Exacto', TEAL, 'Coincidencia exacta de nombre canonico. Maxima precision.'),
        ('Tier 0.6 — variant_of', INDIGO, 'El ingrediente es una variante regional (aguacate ↔ palta).'),
        ('Tier 0.3 — derived_from', PURPLE, 'Ingrediente derivado (harina de trigo ← trigo).'),
        ('Fallback pg_trgm', CORAL, 'Similitud trigramas si score < umbral. Cubre errores de voz o typos.'),
    ]
    for (label, color, desc) in tiers:
        story.append(bullet(f'{label}: {desc}', color=color))
    story.append(sp(8))
    story.append(hr())

    # -----------------------------------------------------------------------
    # 4.4 DISENO DE DESPLIEGUE
    # -----------------------------------------------------------------------
    story.append(sp(6))
    story.append(h1('4.4  Diseno de Despliegue'))
    story.append(sp(6))

    story.append(h2('4.4a  Diagrama de Swimlanes'))
    story.append(body(
        'El entorno de ejecucion se divide en tres carriles: la maquina local del '
        'desarrollador con Docker y uvicorn, la nube AWS con Alexa y Lambda, '
        'y los servicios externos (Cookidoo y ngrok).'
    ))
    story.append(sp(6))

    story.append(KeepTogether([
        fig3_swimlanes(),
        sp(4),
        caption('Figura 3 — Diagrama de despliegue por swimlanes: Local, Cloud AWS, Servicios externos'),
    ]))
    story.append(sp(6))

    story.append(h2('4.4b  Configuracion de puertos y URLs'))
    ports = [
        ('PostgreSQL', '5433', 'Puerto no estandar para evitar colision con Postgres nativo de Windows en 5432'),
        ('FastAPI / uvicorn', '8000', 'Puerto local. Expuesto via ngrok con subdominio fijo'),
        ('ngrok tunnel', '443 (HTTPS)', 'underdone-snide-onstage.ngrok-free.dev → localhost:8000'),
        ('Alexa / Lambda', 'AWS endpoint', 'Lambda invoca el URL de ngrok como endpoint del backend'),
    ]
    story.append(tabla_simple(
        ['Componente', 'Puerto', 'Observacion'],
        ports,
        col_widths=[CONTENT_W * 0.20, CONTENT_W * 0.15, CONTENT_W * 0.65]
    ))
    story.append(sp(6))

    story.append(h2('4.4c  Arranque del sistema'))
    steps = [
        '1. docker compose up -d    # Levanta PostgreSQL en :5433',
        '2. uvicorn alexa_server:app --reload --port 8000',
        '3. ngrok http --url=underdone-snide-onstage.ngrok-free.dev 8000',
        '4. Verificar Lambda apunta al URL de ngrok',
        '5. Probar con: curl /health → {"status":"ok"}',
    ]
    for s in steps:
        story.append(Paragraph(s, V2Code))
    story.append(sp(8))
    story.append(hr())

    # -----------------------------------------------------------------------
    # 4.5 CASOS DE USO
    # -----------------------------------------------------------------------
    story.append(sp(6))
    story.append(h1('4.5  Casos de Uso'))
    story.append(sp(6))

    story.append(h2('4.5a  Flujo principal — Consulta por ingredientes'))
    story.append(sp(6))

    story.append(KeepTogether([
        fig4_flowchart_uc(),
        sp(4),
        caption('Figura 4 — Flowchart del caso de uso principal con rombo de decision de matching'),
    ]))
    story.append(sp(6))

    story.append(h2('4.5b  Casos de uso detallados'))
    use_cases = [
        ('CU-01: Consultar recetas', 'Usuario dicta ingredientes → Alexa → Lambda → /match → FastAPI devuelve lista de recetas.'),
        ('CU-02: Guardar receta', 'Usuario elige receta → Lambda llama /match-and-save-text → FastAPI autentica en Cookidoo y guarda en coleccion "DIETA ANDRES".'),
        ('CU-03: Ingrediente no reconocido', 'Backend no encuentra el termino en BD → se registra en tabla not_found → Alexa informa al usuario.'),
        ('CU-04: Sinonimo regional', 'Usuario dice "palta" → normalize.py lo canonicaliza → match por edge variant_of con peso 0.6.'),
        ('CU-05: Error de pronunciacion', 'ASR transcribe mal → pg_trgm fallback con similitud trigramas recupera el ingrediente correcto.'),
    ]
    story.append(tabla_simple(
        ['Caso de Uso', 'Descripcion del flujo'],
        use_cases,
        col_widths=[CONTENT_W * 0.25, CONTENT_W * 0.75]
    ))
    story.append(sp(8))
    story.append(hr())

    # -----------------------------------------------------------------------
    # 4.6 EVALUACION Y METRICAS
    # -----------------------------------------------------------------------
    story.append(sp(6))
    story.append(h1('4.6  Evaluacion y Metricas de Rendimiento'))
    story.append(sp(6))

    story.append(h2('4.6a  Metricas de latencia'))
    story.append(sp(4))
    story.append(kpi_row([
        ('~165ms', '/match-text\nlatencia media', TEAL),
        ('~700ms', '/match-and-save-text\n(con login Cookidoo)', AMBER),
        ('< 1s', 'Objetivo RF-05\ncumplido', colors.HexColor('#2e7d32')),
        ('cacheado', 'Login Cookidoo\ntras 1a peticion', INDIGO),
    ]))
    story.append(sp(8))

    story.append(h2('4.6b  Resultados de pruebas funcionales'))
    story.append(body(
        'Se ejecutaron 10 casos de prueba cubriendo los escenarios principales. '
        'Todos pasaron satisfactoriamente (10/10 OK).'
    ))
    story.append(sp(4))

    test_cases = [
        ('TC-01: Ingredientes exactos', 'Devuelve recetas con 100% de ingredientes disponibles. PASS'),
        ('TC-02: Sinonimo "palta"', 'Reconoce aguacate via edge variant_of. PASS'),
        ('TC-03: Plural "tomates"', 'normalize.py lo canonicaliza a "tomate". PASS'),
        ('TC-04: Ingrediente desconocido', 'Se registra en not_found, no silencia. PASS'),
        ('TC-05: Typo de voz "harina de trico"', 'pg_trgm fallback encuentra "harina de trigo". PASS'),
        ('TC-06: Guardar receta', 'POST /match-and-save-text persiste en coleccion Cookidoo. PASS'),
        ('TC-07: Lista vacia de ingredientes', 'Devuelve error 422 con mensaje claro. PASS'),
        ('TC-08: Receta ya guardada', 'Cookidoo API devuelve 409; el sistema lo maneja. PASS'),
        ('TC-09: Re-login ante 401', 'FastAPI renueva sesion automaticamente. PASS'),
        ('TC-10: Health check', 'GET /health → {"status":"ok"} < 50ms. PASS'),
    ]
    story.append(tabla_2col(test_cases, w1=CONTENT_W * 0.35, w2=CONTENT_W * 0.65))
    story.append(sp(8))
    story.append(hr())

    # -----------------------------------------------------------------------
    # 4.7 HERRAMIENTAS Y TECNOLOGIAS
    # -----------------------------------------------------------------------
    story.append(sp(6))
    story.append(h1('4.7  Herramientas y Tecnologias Empleadas'))
    story.append(sp(6))

    story.append(h2('4.7a  Stack tecnologico por categoria'))
    story.append(sp(4))

    categories = [
        ('▶  Backend / API', TEAL, [
            'FastAPI 0.111 — Framework ASGI Python para los endpoints REST',
            'uvicorn — Servidor ASGI con recarga en caliente para desarrollo',
            'psycopg[binary] 3.x — Driver asincrono PostgreSQL (asyncpg incompatible con Python 3.14)',
            'Python 3.14 — WindowsSelectorEventLoopPolicy forzada para compatibilidad async',
        ]),
        ('●  Base de datos', INDIGO, [
            'PostgreSQL 16 (Docker, puerto 5433)',
            'pg_trgm — Extension para similitud fuzzy de cadenas',
            'Esquema: schema.sql + migrate_001.sql + edges_seed.sql',
        ]),
        ('■  Capa de voz', colors.HexColor('#1565c0'), [
            'Amazon Alexa Skills Kit — Modelo de voz con intent SearchIngredients',
            'AMAZON.SearchQuery slot — Captura frase libre sin vocabulario predefinido',
            'AWS Lambda (Node.js 20.x) — Intermediario entre Alexa y el backend',
        ]),
        ('▶  Infraestructura / DevOps', colors.HexColor('#e65100'), [
            'Docker Compose — Contenedor PostgreSQL reproducible',
            'ngrok (subdominio fijo) — Tunel HTTPS para exposicion local sin cambio de URL',
            'Git + GitHub — Control de versiones; .env nunca versionado',
        ]),
        ('●  Integracion Cookidoo', colors.HexColor('#4a148c'), [
            'cookidoo.es/search/es-ES — Endpoint publico para descubrir IDs de recetas',
            'Sesion autenticada cacheada — Re-login automatico ante respuesta 401',
            'ingest.py — Pipeline streaming fetch→persist con SAVEPOINT por lotes',
        ]),
        ('■  Normalizacion / NLP', colors.HexColor('#00695c'), [
            'normalize.py — Canonicalizacion determinista: compounds preservados, cuantificadores eliminados',
            '_greedy_ngram_match — Tokenizacion greedy en el backend (no en Lambda ni Alexa)',
            'ingredient_edges — Grafo de sinonimos (variant_of, derived_from) gestionado en BD',
        ]),
    ]

    for (cat_title, cat_color, items) in categories:
        story.append(h3(cat_title))
        for item in items:
            story.append(bullet(item, color=cat_color, indent=8))
        story.append(sp(4))

    story.append(sp(6))
    story.append(h2('4.7b  Decisiones de diseno clave'))
    decisions = [
        ('¿Por que psycopg y no asyncpg?',
         'asyncpg no es compatible con Python 3.14. psycopg[binary] con WindowsSelectorEventLoopPolicy es la alternativa funcional documentada en DIARIO_TFG.md §6.'),
        ('¿Por que AMAZON.SearchQuery?',
         'Permite capturar ingredientes en frase libre sin mantener un vocabulario en el modelo de Alexa. La tokenizacion vive en el backend, que tiene acceso a la BD.'),
        ('¿Por que puerto 5433?',
         'Windows instala PostgreSQL nativo en 5432. El contenedor Docker usa 5433 para evitar la colision. Configurado en .env.'),
        ('¿Por que subdominio ngrok fijo?',
         'La Lambda de AWS necesita una URL estable. El subdominio reservado underdone-snide-onstage.ngrok-free.dev no cambia entre reinicios.'),
        ('¿Por que BD como unica fuente de verdad?',
         'Centraliza el vocabulario. Si un ingrediente no esta en la tabla ingredients, va a not_found y se investiga. Nunca se silencia ni se hardcodea.'),
    ]
    story.append(tabla_2col(decisions, w1=CONTENT_W * 0.35, w2=CONTENT_W * 0.65))
    story.append(sp(8))
    story.append(hr())

    # -----------------------------------------------------------------------
    # 4.8 CONCLUSIONES DE DISENO
    # -----------------------------------------------------------------------
    story.append(sp(6))
    story.append(h1('4.8  Conclusiones del Diseno'))
    story.append(sp(6))

    story.append(body(
        'El diseno resultante es un sistema modular y mantenible donde cada capa '
        'tiene una responsabilidad bien delimitada. La separacion entre la capa de '
        'voz (Alexa/Lambda), el motor de matching (FastAPI/Python) y el almacenamiento '
        '(PostgreSQL) permite evolucionar cada componente de forma independiente.'
    ))
    story.append(sp(4))

    highlights = [
        'Modularidad: cambiar el motor de BD o el proveedor de voz no afecta al resto.',
        'Observabilidad: tabla not_found como log de ingredientes no reconocidos.',
        'Resiliencia: reintentos con backoff, re-login automatico, SAVEPOINT por lotes.',
        'Cobertura linguistica: tiers de matching + pg_trgm cubren variantes regionales y errores ASR.',
        'Bajo acoplamiento: Lambda solo conoce la URL del endpoint; no contiene logica de negocio.',
    ]
    for h in highlights:
        story.append(bullet(h, color=TEAL))

    story.append(sp(10))
    story.append(italic('Fin de la Seccion 4 — Diseno del Proyecto'))
    story.append(sp(6))

    return story


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'Seccion4_V2_Moderna.pdf'
    )
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=1.8 * cm,
        bottomMargin=1.4 * cm,
        title='Seccion 4 — Diseno del Proyecto (V2 Moderna)',
        author='TFG Thermomix-Alexa',
    )
    story = build_story()
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(f'PDF generado correctamente: {output_path}')


if __name__ == '__main__':
    main()
