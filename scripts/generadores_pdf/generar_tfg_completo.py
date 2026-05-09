# -*- coding: utf-8 -*-
"""
generar_tfg_completo.py  —  v2
Genera "Andrés Carrero Fraile - TFG - Thermovoz.pdf"
Arquitectura: AWS (Lambda + API Gateway + RDS). Sin Docker ni ngrok.
Estilo: prosa narrativa, sin repeticiones, Times New Roman 12pt.
Ejecutar: python generar_tfg_completo.py
"""
from __future__ import annotations
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable, NextPageTemplate,
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.platypus.flowables import Flowable
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Circle
from reportlab.graphics import renderPDF

# Importar diagramas del motor (E/R, flowchart)
_here = Path(__file__).parent
sys.path.insert(0, str(_here))
try:
    from gen_v2_moderna import fig2_er, fig4_flowchart_uc
    _FIGS_OK = True
except Exception:
    _FIGS_OK = False

# ── Paleta ────────────────────────────────────────────────────────────────────
TEAL        = colors.HexColor('#00695c')
TEAL_LIGHT  = colors.HexColor('#e0f2f1')
AMBER       = colors.HexColor('#ff8f00')
GREEN_DARK  = colors.HexColor('#1b5e20')
CORAL       = colors.HexColor('#ef5350')
GRAY        = colors.HexColor('#9e9e9e')
GRAY_DARK   = colors.HexColor('#424242')
GRAY_LIGHT  = colors.HexColor('#eeeeee')
GRAY_BG     = colors.HexColor('#f5f5f5')
BLUE        = colors.HexColor('#0277bd')
PURPLE      = colors.HexColor('#6a1b9a')
ORANGE      = colors.HexColor('#e65100')
WHITE       = colors.white

# ── Geometría ─────────────────────────────────────────────────────────────────
PAGE_W, PAGE_H = A4
LM = RM = 2.5 * cm
TM = 3.0 * cm
BM = 2.5 * cm
CW = PAGE_W - LM - RM

OUTPUT = (Path(__file__).parent.parent.parent
          / "docs" / "entregables"
          / "Andrés Carrero Fraile - TFG - Thermovoz.pdf")


# ── Canvas callbacks ──────────────────────────────────────────────────────────

def _hf(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(TEAL)
    canvas.rect(0, PAGE_H - 1.4*cm, PAGE_W, 1.4*cm, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont('Helvetica-Bold', 7.5)
    canvas.drawString(LM, PAGE_H - 0.85*cm,
                      'TFG Thermovoz  |  IES Domenico Scarlatti – Tutor Goyo')
    canvas.setFillColor(AMBER)
    canvas.circle(PAGE_W - 1.2*cm, PAGE_H - 0.7*cm, 0.3*cm, fill=1, stroke=0)
    canvas.setFillColor(TEAL)
    canvas.rect(0, 0, PAGE_W, 1.0*cm, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont('Helvetica', 7.5)
    canvas.drawString(LM, 0.32*cm, 'Thermovoz  |  Andrés Carrero Fraile')
    canvas.drawRightString(PAGE_W - RM, 0.32*cm, f'Página {doc.page}')
    canvas.restoreState()


def _cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(TEAL)
    canvas.rect(0, PAGE_H - 5*cm, PAGE_W, 5*cm, fill=1, stroke=0)
    canvas.setFillColor(AMBER)
    canvas.rect(0, PAGE_H - 5.4*cm, PAGE_W, 0.4*cm, fill=1, stroke=0)
    canvas.setFillColor(AMBER)
    canvas.circle(PAGE_W - 1.8*cm, PAGE_H - 2.5*cm, 0.55*cm, fill=1, stroke=0)
    canvas.setFillColor(TEAL)
    canvas.rect(0, 0, PAGE_W, 1.2*cm, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont('Helvetica', 8)
    canvas.drawString(LM, 0.4*cm,
                      'Thermovoz  |  Andrés Carrero Fraile  |  IES Domenico Scarlatti  |  2025-2026')
    canvas.restoreState()


# ── DocTemplate ───────────────────────────────────────────────────────────────

class TFGDoc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, **kw)
        cover_frame = Frame(LM, BM, CW, PAGE_H - BM - 1.2*cm, id='cover')
        body_frame  = Frame(LM, BM, CW, PAGE_H - TM - BM, id='body')
        self.addPageTemplates([
            PageTemplate('Cover',  frames=[cover_frame], onPage=_cover),
            PageTemplate('Normal', frames=[body_frame],  onPage=_hf),
        ])

    def afterFlowable(self, flowable):
        if isinstance(flowable, _Heading):
            self.notify('TOCEntry', (flowable.level, flowable.text, self.page))


# ── Estilos ───────────────────────────────────────────────────────────────────

def _make_styles():
    ss = getSampleStyleSheet()
    def add(name, **kw):
        if name not in ss:
            ss.add(ParagraphStyle(name=name, **kw))
        return ss[name]
    add('Body', fontName='Times-Roman', fontSize=12, leading=18,
        alignment=TA_JUSTIFY, textColor=GRAY_DARK, spaceBefore=3, spaceAfter=5)
    add('Blt', fontName='Times-Roman', fontSize=11, leading=17,
        alignment=TA_LEFT, textColor=GRAY_DARK, leftIndent=14, spaceBefore=2, spaceAfter=2)
    add('Code', fontName='Courier', fontSize=8.5, leading=12,
        textColor=GRAY_DARK, backColor=TEAL_LIGHT, leftIndent=8, spaceBefore=3, spaceAfter=3)
    add('Cap', fontName='Helvetica-Oblique', fontSize=8.5, leading=11,
        textColor=GRAY, alignment=TA_CENTER, spaceBefore=2, spaceAfter=8)
    add('TH', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=WHITE)
    add('TD', fontName='Times-Roman', fontSize=9.5, leading=13, textColor=GRAY_DARK)
    add('TDc', fontName='Times-Roman', fontSize=9.5, leading=13,
        textColor=GRAY_DARK, alignment=TA_CENTER)
    add('CvTitle', fontName='Helvetica-Bold', fontSize=26, leading=34, textColor=WHITE)
    add('CvSub', fontName='Helvetica', fontSize=14, leading=20, textColor=TEAL_LIGHT)
    add('CvMeta', fontName='Helvetica', fontSize=12, leading=18, textColor=GRAY_DARK)
    add('TocH1', fontName='Times-Bold', fontSize=12, leading=18,
        textColor=TEAL, leftIndent=0, spaceBefore=5, spaceAfter=1)
    add('TocH2', fontName='Times-Roman', fontSize=11, leading=16,
        textColor=GRAY_DARK, leftIndent=18, spaceBefore=1, spaceAfter=0)
    return ss

S = _make_styles()


# ── Flowables de marca ────────────────────────────────────────────────────────

class _Heading(Flowable):
    def __init__(self, text, level=0, width=CW):
        super().__init__()
        self.text = text
        self.level = level
        self._w = width

    def wrap(self, aw, ah):
        self._h = 28 if self.level == 0 else 20
        return (self._w, self._h)

    def draw(self):
        c = self.canv
        if self.level == 0:
            c.setFillColor(TEAL)
            c.rect(0, 0, self._w, 28, fill=1, stroke=0)
            c.setFillColor(AMBER)
            c.circle(self._w - 14, 14, 7, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont('Helvetica-Bold', 11)
            c.drawString(10, 9, self.text)
        else:
            c.setFillColor(AMBER)
            c.rect(0, 0, 4, 20, fill=1, stroke=0)
            c.setFillColor(TEAL)
            c.setFont('Helvetica-Bold', 10)
            c.drawString(10, 6, self.text)


class KpiCard(Flowable):
    def __init__(self, value, label, color=TEAL, cw=None):
        super().__init__()
        self.value = value
        self.label = label
        self.color = color
        self._cw = cw or 110
        self._h = 50

    def wrap(self, aw, ah):
        return (self._cw, self._h)

    def draw(self):
        c = self.canv
        c.setFillColor(self.color)
        c.roundRect(1, 1, self._cw - 6, self._h - 2, 6, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont('Helvetica-Bold', 15)
        c.drawCentredString((self._cw - 4) / 2, 30, self.value)
        c.setFont('Helvetica', 7)
        for i, ln in enumerate(self.label.split('\n')):
            c.drawCentredString((self._cw - 4) / 2, 17 - i * 9, ln)


# ── Helpers ───────────────────────────────────────────────────────────────────

def sp(n=6):  return Spacer(1, n)
def pb():     return PageBreak()

def sec(text):
    return [sp(6), _Heading(text, 0), sp(8)]

def sub(text):
    return [sp(5), _Heading(text, 1), sp(4)]

def subsub(text):
    return [Paragraph(f'<font color="#ff8f00"><b>{text}</b></font>',
                      ParagraphStyle('_ss', fontName='Helvetica-Bold', fontSize=10,
                                     textColor=AMBER, spaceBefore=8, spaceAfter=3))]

def body(t):  return Paragraph(t, S['Body'])
def blt(t):   return Paragraph(f'<font color="#00695c">●</font>  {t}', S['Blt'])
def cap(t):   return Paragraph(t, S['Cap'])

def tbl(data, cols, hrows=1, alt=True):
    cmds = [
        ('BACKGROUND',    (0, 0), (-1, hrows-1), TEAL),
        ('TEXTCOLOR',     (0, 0), (-1, hrows-1), WHITE),
        ('FONTNAME',      (0, 0), (-1, hrows-1), 'Helvetica-Bold'),
        ('FONTSIZE',      (0, 0), (-1, -1),       9),
        ('LEADING',       (0, 0), (-1, -1),       13),
        ('VALIGN',        (0, 0), (-1, -1),       'MIDDLE'),
        ('ALIGN',         (0, 0), (-1, -1),       'LEFT'),
        ('GRID',          (0, 0), (-1, -1),       0.4, GRAY_LIGHT),
        ('LEFTPADDING',   (0, 0), (-1, -1),       5),
        ('RIGHTPADDING',  (0, 0), (-1, -1),       5),
        ('TOPPADDING',    (0, 0), (-1, -1),       4),
        ('BOTTOMPADDING', (0, 0), (-1, -1),       4),
    ]
    if alt:
        cmds.append(('ROWBACKGROUNDS', (0, hrows), (-1, -1), [WHITE, GRAY_BG]))
    return Table(data, colWidths=cols, style=TableStyle(cmds), repeatRows=hrows)

def p(t, st='TD'):   return Paragraph(t, S[st])
def ph(t):           return Paragraph(t, S['TH'])

def kpi_row(items):
    cw = int(CW / len(items)) - 4
    cells = [[KpiCard(v, l, c, cw) for v, l, c in items]]
    t = Table(cells, colWidths=[cw + 4] * len(items))
    t.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), 2),
        ('RIGHTPADDING', (0,0), (-1,-1), 2),
    ]))
    return t

def _stub(label, h=60):
    d = Drawing(CW, h)
    d.add(Rect(0, 0, CW, h, fillColor=GRAY_BG, strokeColor=GRAY_LIGHT, strokeWidth=0.8))
    d.add(String(CW/2, h/2 - 5, label, fontSize=9, fillColor=GRAY,
                 fontName='Helvetica-Oblique', textAnchor='middle'))
    return d


# ── Diagramas ─────────────────────────────────────────────────────────────────

def fig1_aws():
    """Pipeline AWS: Alexa→Lambda Node.js→API GW→Lambda Python→RDS."""
    W, H = CW, 290
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=colors.HexColor('#fafafa'),
               strokeColor=GRAY_LIGHT, strokeWidth=0.5))

    nodos = [
        ('Alexa Skill\n(Voz + NLU)',      colors.HexColor('#00897b')),
        ('AWS Lambda\n(Node.js 20)',       colors.HexColor('#0277bd')),
        ('API Gateway\n(HTTP API)',        colors.HexColor('#283593')),
        ('Lambda Backend\n(Python+Mangum)',colors.HexColor('#4527a0')),
        ('RDS PostgreSQL\n(db.t4g.micro)', colors.HexColor('#6a1b9a')),
    ]
    etiquetas = ['audio / intent', 'HTTPS JSON', 'POST /match-text', 'psycopg SQL']
    bw, bh = 130, 32
    cx = W / 2
    gap = 46
    top = H - 38
    posY = [top - i * gap for i in range(len(nodos))]

    for i, ((lbl, col), yp) in enumerate(zip(nodos, posY)):
        bx, by = cx - bw/2, yp - bh/2
        d.add(Rect(bx+3, by-3, bw, bh, fillColor=colors.HexColor('#cccccc'), strokeColor=None))
        d.add(Rect(bx, by, bw, bh, fillColor=col, strokeColor=WHITE, strokeWidth=1.2))
        lines = lbl.split('\n')
        d.add(String(cx, yp+2, lines[0], fontSize=9, fillColor=WHITE,
                     fontName='Helvetica-Bold', textAnchor='middle'))
        if len(lines) > 1:
            d.add(String(cx, yp-10, lines[1], fontSize=7.5,
                         fillColor=colors.HexColor('#b2dfdb'),
                         fontName='Helvetica', textAnchor='middle'))
        if i < len(etiquetas):
            y_next = posY[i+1] + bh/2
            d.add(Line(cx, yp - bh/2, cx, y_next, strokeColor=AMBER, strokeWidth=1.5))
            mid = (yp - bh/2 + y_next) / 2
            d.add(String(cx + 4, mid, etiquetas[i], fontSize=7.5, fillColor=AMBER,
                         fontName='Helvetica-Oblique', textAnchor='start'))

    # Cookidoo box a la derecha de RDS
    rds_y = posY[-1]
    d.add(Rect(cx + bw/2 + 12, rds_y - 14, 80, 28,
               fillColor=ORANGE, strokeColor=None, rx=4, ry=4))
    d.add(String(cx + bw/2 + 52, rds_y - 1, 'Cookidoo', fontSize=8,
                 fillColor=WHITE, fontName='Helvetica-Bold', textAnchor='middle'))
    d.add(String(cx + bw/2 + 52, rds_y - 12, 'API', fontSize=7.5,
                 fillColor=colors.HexColor('#ffccbc'), fontName='Helvetica', textAnchor='middle'))
    d.add(Line(cx + bw/2, rds_y, cx + bw/2 + 12, rds_y,
               strokeColor=GRAY, strokeWidth=1))

    # SSM + CloudWatch arriba derecha
    for i, (lbl, col) in enumerate([('SSM\nParameter Store', colors.HexColor('#1a6b3c')),
                                     ('CloudWatch\nLogs', colors.HexColor('#8d3a00'))]):
        bx2 = W - 100
        by2 = top - i * 50
        d.add(Rect(bx2, by2 - 15, 90, 28, fillColor=col, strokeColor=None, rx=4, ry=4))
        for li, ln in enumerate(lbl.split('\n')):
            d.add(String(bx2 + 45, by2 + 5 - li * 11, ln, fontSize=7,
                         fillColor=WHITE, fontName='Helvetica-Bold', textAnchor='middle'))
    return d


def fig3_aws_swimlanes():
    """Swimlanes: Capa de Voz / Procesamiento / Almacenamiento (todo AWS)."""
    W, H = CW, 160
    d = Drawing(W, H)
    capas = [
        ('Capa de Voz', colors.HexColor('#e3f2fd'), colors.HexColor('#1565c0')),
        ('Capa de Proceso', colors.HexColor('#f3e5f5'), colors.HexColor('#6a1b9a')),
        ('Almacenamiento', colors.HexColor('#e8f5e9'), colors.HexColor('#1b5e20')),
    ]
    lh = H / 3
    for i, (label, bg, fc) in enumerate(capas):
        y = H - (i+1) * lh
        d.add(Rect(0, y, W, lh, fillColor=bg, strokeColor=GRAY_LIGHT, strokeWidth=0.5))
        d.add(String(5, y + lh/2 - 5, label, fontSize=8, fillColor=fc,
                     fontName='Helvetica-Bold', textAnchor='start'))

    # Componentes en cada capa
    componentes = [
        # Voz: y = H - lh
        (100, H - lh/2, 'Alexa Skill',         colors.HexColor('#00897b')),
        (240, H - lh/2, 'Lambda Node.js 20',   colors.HexColor('#0277bd')),
        # Proceso: y = H - 2*lh
        (100, H - 1.5*lh, 'API Gateway',       colors.HexColor('#283593')),
        (260, H - 1.5*lh, 'Lambda Python 3.12\n(FastAPI + Mangum)', colors.HexColor('#4527a0')),
        # Almacenamiento: y = H - 3*lh
        (100, H - 2.5*lh, 'RDS PostgreSQL\n(db.t4g.micro)', colors.HexColor('#1b5e20')),
        (280, H - 2.5*lh, 'SSM Parameter Store', colors.HexColor('#1a6b3c')),
    ]
    bw, bh = 120, 24
    for cx, cy, lbl, col in componentes:
        d.add(Rect(cx - bw/2 + 2, cy - bh/2 - 2, bw, bh, fillColor=GRAY, strokeColor=None))
        d.add(Rect(cx - bw/2,     cy - bh/2,     bw, bh, fillColor=col, strokeColor=WHITE, strokeWidth=0.7))
        for li, ln in enumerate(lbl.split('\n')):
            d.add(String(cx, cy + 5 - li*10, ln, fontSize=6.5, fillColor=WHITE,
                         fontName='Helvetica-Bold', textAnchor='middle'))
    return d


def fig5_gantt():
    tareas = [
        ('T1 — Análisis y diseño funcional',     0, 1, TEAL),
        ('T2 — Setup entorno + AWS',             1, 1, TEAL),
        ('T3 — Pipeline ingesta Cookidoo',        2, 2, BLUE),
        ('T4 — Normalización + tests',            3, 2, BLUE),
        ('T5 — Motor SQL + Backend FastAPI',      5, 2, BLUE),
        ('T6 — Skill Alexa + Lambda + Cookidoo',  6, 2, PURPLE),
        ('T7 — Pruebas e iteración',              8, 1, AMBER),
        ('T8 — Documentación TFG',                0, 10, GRAY),
        ('T9 — Defensa y entrega',                9, 1, GRAY),
    ]
    W, H = CW, 220
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=GRAY_BG, strokeColor=GRAY_LIGHT, strokeWidth=0.5))
    n, weeks = len(tareas), 10
    lbl_w = 180
    bar_area = W - lbl_w - 8
    wk = bar_area / weeks
    rh = (H - 28) / n
    top = H - 28
    for i in range(weeks):
        x = lbl_w + i * wk
        d.add(String(x + wk/2, top + 10, f'S{i+1}', fontSize=7,
                     fillColor=GRAY, fontName='Helvetica', textAnchor='middle'))
        d.add(Line(x, 0, x, top, strokeColor=GRAY_LIGHT, strokeWidth=0.3))
    for i, (name, start, dur, col) in enumerate(tareas):
        y = top - (i+1)*rh
        d.add(String(3, y + rh/2 - 4, name, fontSize=6.5, fillColor=GRAY_DARK, fontName='Helvetica'))
        bx = lbl_w + start * wk
        d.add(Rect(bx, y+2, dur*wk-2, rh-4, fillColor=col, strokeColor=None, rx=3, ry=3))
    return d


def fig7_tiers():
    W, H = CW, 90
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=GRAY_BG, strokeColor=GRAY_LIGHT, strokeWidth=0.5))
    tiers = [('1.0','Exacto',TEAL), ('0.6','variant_of',BLUE),
             ('0.3','derived_from',PURPLE), ('∼','pg_trgm',AMBER)]
    cw = W / 4
    descs = {'Exacto':'Lemma exacto en BD','variant_of':'Variante regional',
             'derived_from':'Derivado (p.ej. harina←trigo)','pg_trgm':'Fallback fuzzy (ASR)'}
    for i, (score, name, col) in enumerate(tiers):
        x = i * cw + 5
        bw = cw - 10
        d.add(Rect(x, 18, bw, 56, fillColor=col, strokeColor=None, rx=5, ry=5))
        d.add(String(x+bw/2, 56, score, fontSize=14, fillColor=WHITE,
                     fontName='Helvetica-Bold', textAnchor='middle'))
        d.add(String(x+bw/2, 40, name, fontSize=8, fillColor=WHITE,
                     fontName='Helvetica-Bold', textAnchor='middle'))
        d.add(String(x+bw/2, 6, descs[name], fontSize=6.5, fillColor=GRAY_DARK,
                     fontName='Helvetica', textAnchor='middle'))
    return d


def fig8_multiturn():
    W, H = CW, 160
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=GRAY_BG, strokeColor=GRAY_LIGHT, strokeWidth=0.5))
    nodes = [
        (60, 125,'Dicta\ningredientes',TEAL),(165,125,'Alexa lee\ntop-5',TEAL),
        (270,125,'Elige\nordinal',BLUE),(375,125,'Dice\ncolección',BLUE),
        (435,60,'¿Existe\ncolección?',AMBER),(330,60,'Crear\nnueva',GRAY),
        (165,60,'Guardar\ny confirmar',colors.HexColor('#2e7d32')),
    ]
    bw, bh = 80, 26
    for cx, cy, lbl, col in nodes:
        d.add(Rect(cx-bw/2+2, cy-bh/2-2, bw, bh, fillColor=GRAY, strokeColor=None))
        d.add(Rect(cx-bw/2, cy-bh/2, bw, bh, fillColor=col, strokeColor=WHITE, strokeWidth=0.7))
        for li, ln in enumerate(lbl.split('\n')):
            d.add(String(cx, cy+5-li*10, ln, fontSize=7, fillColor=WHITE,
                         fontName='Helvetica-Bold', textAnchor='middle'))
    for x1,y1,x2,y2 in [(100,125,125,125),(205,125,230,125),(310,125,335,125),
                          (415,125,435,73),(415,60,370,60),(290,60,245,60)]:
        d.add(Line(x1,y1,x2,y2, strokeColor=AMBER, strokeWidth=1.2))
    return d


# ══════════════════════════════════════════════════════════════════════════════
# BUILDERS DE SECCIÓN
# ══════════════════════════════════════════════════════════════════════════════

def _portada():
    s = [NextPageTemplate('Cover')]
    s.append(sp(115))
    s.append(Paragraph('Thermovoz', S['CvTitle']))
    s.append(sp(4))
    s.append(Paragraph('Asistente conversacional para Thermomix con Alexa', S['CvSub']))
    s.append(sp(28))
    for txt in ['Trabajo Fin de Grado','Andrés Carrero Fraile','Tutor: Goyo',
                'IES Domenico Scarlatti','Curso académico 2025-2026']:
        s.append(Paragraph(txt, S['CvMeta']))
        s.append(sp(5))
    s.append(pb())
    s.append(NextPageTemplate('Normal'))
    return s


def _indice(toc):
    s = sec('Índice de contenidos')
    toc.levelStyles = [S['TocH1'], S['TocH2']]
    s.append(toc)
    s.append(pb())
    return s


# ── Sección 0 ──────────────────────────────────────────────────────────────────

def _s0():
    s = sec('0. Solicitud de Proyecto')
    s.append(body(
        'Este documento es el Trabajo Fin de Grado del ciclo de Grado Superior de Desarrollo '
        'de Aplicaciones Web (DAW) en el IES Domenico Scarlatti, convocatoria 2025-2026. '
        'Recoge el diseño, la implementación y la evaluación de <b>Thermovoz</b>, un asistente '
        'conversacional que integra Amazon Alexa, AWS Lambda, Amazon RDS y la plataforma '
        'Cookidoo de Vorwerk para sugerir y guardar recetas de Thermomix por voz.'
    ))
    s.append(sp(6))
    rows = [
        [ph('Campo'), ph('Contenido')],
        [p('Título'), p('<b>Thermovoz</b> — Asistente conversacional para Thermomix con Alexa')],
        [p('Integrante'), p('Andrés Carrero Fraile (proyecto individual)')],
        [p('Tipo'), p('Desarrollo de software / Emprendimiento')],
        [p('Centro'), p('IES Domenico Scarlatti')],
        [p('Tutor'), p('Goyo')],
        [p('Curso'), p('2025-2026')],
    ]
    s.append(tbl(rows, [4.5*cm, CW - 4.5*cm]))
    return s


# ── Sección 1 ──────────────────────────────────────────────────────────────────

def _s1():
    s = sec('1. Idea de Negocio. Anteproyecto')
    s += sub('1.1  Origen de la idea')
    s.append(body(
        'La motivación de este proyecto es de carácter cotidiano. Al usar Thermomix en casa surge '
        'con frecuencia la siguiente situación: se tienen ingredientes disponibles en la nevera pero '
        'no se sabe qué recetas oficiales de Cookidoo pueden prepararse con ellos. La búsqueda '
        'manual implica abrir la aplicación, aplicar filtros, y revisar receta a receta. En un '
        'entorno donde ya se dispone de un asistente de voz como Amazon Alexa en el hogar, esa '
        'fricción puede eliminarse completamente: bastaría con decir en voz alta lo que hay en la '
        'nevera para que el sistema sugiera las recetas posibles y las prepare en el dispositivo.'
    ))
    s.append(body(
        'El planteamiento inicial del proyecto contemplaba el uso de un modelo de lenguaje (LLM) '
        'para interpretar los ingredientes de forma libre. Sin embargo, el análisis técnico durante '
        'la fase de diseño descartó ese enfoque por dos razones: el no-determinismo de los LLM '
        'fragmenta el catálogo de ingredientes (la misma entrada puede producir lemas diferentes '
        'en distintas invocaciones), y la latencia de una llamada a una API externa supera el '
        'límite de respuesta de 8 segundos que impone Alexa. La solución adoptada — un normalizador '
        'determinista basado en reglas combinado con un motor de búsqueda SQL — resulta a la vez '
        'más rápida, más fiable y completamente reproducible.'
    ))
    s += sub('1.2  Qué se espera de la aplicación')
    s.append(body(
        'Thermovoz resuelve el problema de la búsqueda de recetas por ingredientes de forma '
        'completamente manos libres. El usuario dicta por voz los ingredientes disponibles, '
        'recibe en menos de un segundo un listado de recetas que puede preparar, elige una por '
        'su número ordinal, y la receta queda guardada en la colección de su cuenta Cookidoo, '
        'lista para cocinarla paso a paso desde la pantalla del Thermomix. Este flujo elimina '
        'los cinco o siete pasos manuales que requiere hoy la app oficial, y tiene un impacto '
        'especial en usuarios con movilidad reducida o con las manos ocupadas durante la cocina.'
    ))
    s += sub('1.3  Sector y contexto de mercado')
    s.append(body(
        'El proyecto se enmarca en el sector de la tecnología del hogar inteligente (<i>Smart Home</i>). '
        'Thermomix cuenta con más de 3 millones de unidades vendidas en España (Vorwerk, 2025) '
        'y cada unidad incluye acceso al catálogo Cookidoo. El segmento de hablantes activos '
        'de Alexa en el país supera los 2 millones de usuarios. Vorwerk no dispone, a fecha '
        'de 2026, de integración oficial entre Alexa y Cookidoo con búsqueda inversa por '
        'ingrediente: Thermovoz ocupa esa brecha. El análisis de mercado completo —incluyendo '
        'el embudo TAM/SAM/SOM, el estudio competitivo y el punto de equilibrio económico— '
        'se desarrolla en la sección 2.5.'
    ))
    s += sub('1.4  Actividad principal y objetivos')
    s.append(body(
        'Thermovoz es un proyecto de desarrollo de software que integra cinco capas tecnológicas: '
        'la skill de voz en Amazon Alexa, la función orquestadora en AWS Lambda (Node.js), el '
        'backend en AWS Lambda (Python + FastAPI + Mangum) detrás de un API Gateway, la base de '
        'datos relacional en Amazon RDS, y la API autenticada de Cookidoo para la escritura de '
        'recetas. Su objetivo es demostrar que, con tecnologías disponibles y de bajo coste, '
        'es posible automatizar de principio a fin el proceso de sugerencia y guardado de recetas '
        'Thermomix a partir de ingredientes dictados por voz, con latencia inferior a un segundo '
        'y sin intervención manual del usuario más allá de hablar.'
    ))
    s.append(body(
        'Los requisitos funcionales y no funcionales que concretan este objetivo se formalizan '
        'en la especificación de la sección 2.4, donde también se justifica la elección de la '
        'arquitectura frente a las alternativas consideradas.'
    ))
    return s


# ── Sección 2 ──────────────────────────────────────────────────────────────────

def _s2():
    s = sec('2. Análisis de la Temática')
    s += sub('2.1  Fuentes e identificación de la información')
    s.append(body(
        'El análisis del proyecto se apoya en dos tipos de fuentes. Las fuentes técnicas incluyen '
        'la documentación oficial de Amazon Alexa Skills Kit, AWS Lambda, API Gateway, FastAPI, '
        'PostgreSQL con la extensión pg_trgm, y el SDK Python de Cookidoo. Las fuentes de '
        'mercado provienen de estudios de Statista (2025) sobre penetración de asistentes de '
        'voz en España, datos de ventas de Vorwerk (2025), y análisis de Bain & Co. y HubSpot '
        '(2024) sobre fidelización de clientes en servicios por suscripción. La exploración '
        'del catálogo real de Cookidoo —mediante el endpoint público '
        '<i>cookidoo.es/search/es-ES</i>— permitió cuantificar el volumen de recetas en español '
        'y las características del dataset, lo cual resultó determinante para el diseño del '
        'pipeline de ingesta descrito en la sección 4.10.'
    ))
    s += sub('2.1b  Estado del arte y alternativas existentes')
    s.append(body(
        'Antes de definir los requisitos del sistema, se realizó una revisión del estado '
        'de la cuestión para identificar soluciones existentes y determinar la brecha '
        'que Thermovoz puede cubrir. El análisis se organizó en cuatro categorías.'
    ))
    s.append(body(
        '<b>Apps oficiales de Cookidoo.</b> La plataforma oficial de Thermomix permite '
        'buscar recetas por categoría, tiempo de preparación o ingrediente principal, '
        'pero no por una lista de ingredientes disponibles. Tampoco existe integración '
        'con asistentes de voz que permita guardar recetas en la cuenta mediante '
        'comandos hablados. La app requiere interacción manual en pantalla para cada '
        'paso del flujo.'
    ))
    s.append(body(
        '<b>Skills de cocina en Alexa.</b> El marketplace de Alexa en España incluye '
        'varias skills de recetas (Allrecipes, BBC Good Food, etc.) que pueden leer '
        'recetas en voz alta. Ninguna de ellas accede al catálogo oficial de Thermomix, '
        'ninguna permite buscar por lista de ingredientes disponibles, y ninguna '
        'guarda la receta en una cuenta de Cookidoo. Su integración con el ecosistema '
        'Thermomix es nula.'
    ))
    s.append(body(
        '<b>Asistentes con modelos de lenguaje (LLM).</b> Asistentes como ChatGPT o '
        'Google Gemini pueden sugerir recetas basadas en ingredientes con naturalidad '
        'conversacional. Sin embargo, sus respuestas no son recetas del catálogo oficial '
        'de Cookidoo —son generadas por el modelo— por lo que no pueden cocinarse '
        'paso a paso en el Thermomix. La latencia de una llamada a la API de un LLM '
        'también supera habitualmente el límite de 8 segundos de Alexa.'
    ))
    s.append(body(
        '<b>Proyectos open-source y de la comunidad.</b> La comunidad de usuarios de '
        'Thermomix ha desarrollado scripts de acceso al catálogo de Cookidoo (el propio '
        'SDK cookidoo-api usado en este proyecto nació de ese ecosistema), pero sin '
        'integración con Alexa ni con un motor de búsqueda por ingredientes. '
        'Thermovoz se apoya en ese trabajo previo y añade la capa de voz, la '
        'normalización lingüística y el motor de matching relacional.'
    ))
    s.append(body(
        'La revisión confirma que el espacio que ocupa Thermovoz —búsqueda por '
        'ingredientes en el catálogo oficial + guardado por voz— no está cubierto por '
        'ninguna solución existente en el mercado español a fecha de 2026.'
    ))

    s += sub('2.2  Necesidades a cubrir y priorización')
    s.append(body(
        'Se identifican tres necesidades ordenadas por impacto en el usuario. La más prioritaria '
        'es la sugerencia de recetas por ingredientes disponibles sin búsqueda manual: el usuario '
        'conoce lo que tiene en casa pero no sabe qué puede preparar, y la fricción de revisar '
        'el catálogo manualmente desincentiva su uso. En segundo lugar, la interacción completamente '
        'manos libres tiene un valor especial de accesibilidad para personas con movilidad '
        'reducida o que están cocinando activamente. En tercer lugar, la reducción del desperdicio '
        'alimentario: saber exactamente qué recetas son posibles con lo que hay motiva a usar '
        'ingredientes que de otro modo podrían caducar.'
    ))
    s.append(body(
        'La necesidad no está cubierta hoy por Vorwerk: la app Cookidoo permite filtrar por '
        '"ingrediente principal" pero no por una lista de ingredientes disponibles, y ninguna '
        'skill de Alexa en el marketplace español accede al catálogo oficial de Thermomix ni '
        'permite guardar recetas en la cuenta del usuario.'
    ))
    s += sub('2.3  Aspectos que facilitan y dificultan la intervención')
    s.append(body(
        'Los principales factores favorables son la existencia de un SDK Python no oficial para '
        'Cookidoo que permite autenticarse y escribir colecciones, la presencia de un endpoint '
        'público de búsqueda sin login que facilita la ingesta del catálogo, la capa gratuita '
        'permanente de AWS (Lambda e API Gateway para volúmenes bajos), y la madurez de '
        'PostgreSQL con pg_trgm para búsqueda difusa sin dependencias externas.'
    ))
    s.append(body(
        'En el lado contrario, el obstáculo más importante es que Cookidoo no dispone de una '
        'API pública oficial con búsqueda inversa por ingrediente, lo que obliga a construir y '
        'mantener un catálogo local. Además, el endpoint de búsqueda devuelve una cola paneuropea '
        '—recetas en varios idiomas— que requiere filtrado y estrategias específicas de consulta '
        'para maximizar la cobertura en español. Por último, el reconocimiento automático de voz '
        '(ASR) de Alexa puede transcribir mal ingredientes con grafías poco frecuentes, lo que '
        'exige un mecanismo de recuperación por similitud fonética.'
    ))
    s += sub('2.4  Especificación de Requisitos Software (ERS)')
    s.append(body(
        'La especificación delimita el alcance del sistema, distinguiendo entre lo que debe hacer '
        '(requisitos funcionales) y cómo debe comportarse (requisitos no funcionales). La solución '
        'elegida —normalización por reglas más motor SQL— se justifica al final de este apartado '
        'comparándola con las alternativas descartadas.'
    ))
    rf_rows = [
        [ph('ID'), ph('Descripción')],
        [p('RF-01'), p('El sistema acepta una lista de ingredientes dictados por voz en lenguaje natural.')],
        [p('RF-02'), p('Devuelve únicamente recetas para las que el usuario dispone de todos los ingredientes requeridos.')],
        [p('RF-03'), p('Gestiona sinónimos y variantes regionales de ingredientes (aguacate/palta, patata/papa).')],
        [p('RF-04'), p('Permite guardar la receta seleccionada en una colección elegida de la cuenta Cookidoo del usuario.')],
        [p('RF-05'), p('Responde con latencia inferior a 1 segundo en condiciones normales.')],
        [p('RF-06'), p('El vocabulario de ingredientes se gestiona en la base de datos; el modelo de Alexa no contiene listas estáticas de ingredientes.')],
    ]
    s.append(tbl(rf_rows, [1.5*cm, CW - 1.5*cm]))
    s.append(sp(6))
    rnf_rows = [
        [ph('ID'), ph('Descripción')],
        [p('RNF-01'), p('Disponibilidad continua del backend (AWS Lambda con provisioned concurrency opcional).')],
        [p('RNF-02'), p('Seguridad: credenciales almacenadas en SSM Parameter Store; nunca en el código ni en logs.')],
        [p('RNF-03'), p('Mantenibilidad: la BD es la única fuente de verdad para el vocabulario; ingredientes desconocidos van a tabla not_found y se investigan.')],
        [p('RNF-04'), p('Portabilidad: el código Python es idéntico en desarrollo local y en Lambda (Python 3.12).')],
        [p('RNF-05'), p('Escalabilidad: ingesta por lotes con SAVEPOINT, reintentos con backoff exponencial y re-login automático ante 401.')],
    ]
    s.append(tbl(rnf_rows, [1.8*cm, CW - 1.8*cm]))
    s.append(sp(6))
    s.append(body(
        'Se evaluaron tres enfoques para resolver el problema de interpretación de ingredientes. '
        'Un buscador clásico con <i>split</i> por coma descarta correctamente frases multipalabra '
        'como "caldo de pollo". Un LLM completo (GPT-4o, Claude Sonnet) ofrece máxima '
        'flexibilidad pero produce resultados no deterministas —la misma entrada puede lematizar '
        'de forma diferente en distintas invocaciones, fragmentando el catálogo— y su latencia '
        'supera el límite de 8 segundos de Alexa. La solución adoptada combina un normalizador '
        'determinista por reglas con un motor SQL de matching por niveles de confianza: devuelve '
        'siempre el mismo resultado para la misma entrada, opera en menos de 200 ms sobre RDS, '
        'y no tiene coste de API. El normalizador se describe en detalle en la sección 4.9.'
    ))
    s.append(sp(6))
    s.append(body(
        'El estudio de viabilidad confirma que el proyecto es técnica, económica y temporalmente '
        'factible. Desde el punto de vista técnico, todas las tecnologías empleadas son maduras '
        'y están bien documentadas; el único riesgo es la dependencia de una API no oficial de '
        'Cookidoo, abordada en la sección 4.3. Económicamente, el coste de operación en AWS es '
        'de aproximadamente 14 €/mes (cero el primer año con la capa gratuita). En cuanto al '
        'tiempo, las 10 semanas del proyecto intermodular son suficientes para construir el '
        'prototipo funcional, siendo la ingesta inicial del catálogo la tarea más costosa en horas.'
    ))

    s += subsub('Análisis DAFO')
    s.append(body(
        'El análisis DAFO recoge los factores internos —Fortalezas y Debilidades, propios del '
        'sistema— y los externos —Oportunidades y Amenazas, del entorno de mercado y tecnológico.'
    ))
    dafo_rows = [
        [ph('Fortalezas'), ph('Oportunidades')],
        [p('Latencia media de matching inferior a 200 ms, muy por debajo del límite '
           'de 8 s de Alexa. Motor determinista con 138 tests OK. Catálogo real de '
           'Cookidoo en español. Arquitectura modular: cada capa es reemplazable sin '
           'afectar al resto. Coste de producción AWS prácticamente cero el primer año.'),
         p('Vorwerk no ofrece integración oficial Alexa-Cookidoo con búsqueda por '
           'ingredientes: Thermovoz ocupa ese espacio. Mercado de 3M+ usuarios Thermomix '
           'en España. Alexa presente en 2M+ hogares españoles. Expansión a LatAm '
           'con cambios mínimos en el normalizador. Alto impacto en accesibilidad.')],
        [ph('Debilidades'), ph('Amenazas')],
        [p('Dependencia de una API no oficial de Cookidoo: un cambio de Vorwerk puede '
           'romper la ingesta o la autenticación. Sistema single-user en su versión actual '
           '(las credenciales de Cookidoo son del desarrollador). La ingesta del catálogo '
           'no está automatizada en AWS por falta de NAT Gateway.'),
         p('Vorwerk puede lanzar una integración oficial con Alexa, convirtiéndose en '
           'competidor directo con ventaja de distribución. Amazon puede cambiar las '
           'condiciones del ecosistema de skills. Si la IP de AWS es bloqueada por '
           'Cookidoo, la ingesta de actualizaciones queda paralizada.')],
    ]
    s.append(tbl(dafo_rows, [CW/2, CW/2], hrows=0, alt=False))

    s.append(sp(6))
    s.append(body(
        'Con el alcance técnico definido, el siguiente bloque describe cómo se planificó y '
        'presupuestó la intervención.'
    ))
    return s


def _s2_mercado():
    """Estudio de mercado compacto."""
    s = []
    s += sub('2.5  Estudio de mercado y análisis competitivo')
    s.append(body(
        'Para cuantificar el potencial real del producto se aplica el embudo TAM-SAM-SOM sobre '
        'el mercado español, que es donde se lanzaría la skill en primer lugar y donde reside '
        'la mayor concentración de usuarios de Thermomix con Alexa en casa.'
    ))
    tam_rows = [
        [ph('Capa'), ph('Definición'), ph('Volumen'), ph('Fuente')],
        [p('TAM'), p('Hogares con Thermomix activo (TM5/TM6) en España'),
         p('750.000'), p('Vorwerk 2025; ~50 % de 1,5 M unidades vendidas.')],
        [p('SAM'), p('TAM con altavoz Alexa o Echo en el hogar'),
         p('225.000'), p('Penetración voz hogar ES ~30 % (IDC/Statista 2024).')],
        [p('SOM'), p('Alcanzable en año 1 con marketing orgánico'),
         p('4.500'), p('2 % del SAM via comunidades Thermomix y TFG.')],
    ]
    s.append(tbl(tam_rows, [1.8*cm, 6.5*cm, 2.5*cm, CW - 10.8*cm]))
    s.append(sp(4))
    s.append(body(
        'Con el modelo freemium estándar en el ecosistema de skills Alexa (plan gratuito con '
        'límite de consultas diarias + plan Premium a 1,99 €/mes), el punto de equilibrio se '
        'alcanza con tan solo 650 usuarios activos mensuales —el 0,29 % del SAM—, lo que hace '
        'el proyecto económicamente viable incluso con un margen de captación muy conservador. '
        'El análisis de sensibilidad desarrollado en el estudio de mercado completo (entregable '
        'adjunto) muestra que a 4.500 MAU el margen neto supera los 100 €/mes, suficiente para '
        'cubrir costes y reinvertir en el catálogo.'
    ))
    s.append(body(
        'En cuanto a la competencia, la app oficial de Cookidoo no resuelve la búsqueda por '
        'lista de ingredientes disponibles ni está integrada con Alexa. Las skills genéricas de '
        'cocina del marketplace español no acceden al catálogo oficial de Thermomix. La amenaza '
        'real es que Vorwerk decida lanzar una integración oficial; por ese motivo, la '
        'recomendación estratégica del estudio de mercado es presentar Thermovoz a Vorwerk como '
        'propuesta de partnership antes que como producto competidor.'
    ))
    return s


# ── Sección 3 ──────────────────────────────────────────────────────────────────

def _s3():
    s = sec('3. Planificación de la Intervención')
    s.append(body(
        'La puesta en marcha de Thermovoz como actividad económica en España requiere dar de alta '
        'la actividad como autónomo (RETA), cumplir las obligaciones fiscales periódicas y, si '
        'se contrata personal, respetar la normativa laboral y de prevención de riesgos. El '
        'escenario de partida es el más habitual en proyectos TIC de primer emprendimiento: '
        'autónomo individual sin empleados, con previsión de transformarse en SLU en el año 2 '
        'si los ingresos lo justifican.'
    ))
    fiscal_rows = [
        [ph('Bloque'), ph('Obligación'), ph('Periodicidad'), ph('Coste / Observación')],
        [p('Fiscal'), p('Alta censal — modelo 036; epígrafe IAE 763'), p('Una vez'), p('Gratuito')],
        [p('Fiscal'), p('Declaración de IVA — modelos 303 y 390'), p('Trimestral + anual'), p('Tipo 21 %')],
        [p('Fiscal'), p('Pago fraccionado IRPF — modelo 130 y declaración 100'), p('Trimestral + anual'), p('20 % rdto. neto')],
        [p('Laboral'), p('Alta en RETA — tarifa plana 80 €/mes (año 1)'), p('Mensual'), p('960 €/año')],
        [p('Laboral'), p('Cotización ordinaria por ingresos reales (año 2+)'), p('Mensual'), p('230–310 €/mes')],
        [p('PRL'), p('Coordinación actividades empresariales — Art. 24 LPRL'), p('Si trabaja en sede cliente'), p('Sin coste')],
    ]
    s.append(tbl(fiscal_rows, [2.2*cm, 6.5*cm, 2.8*cm, CW - 11.5*cm]))

    s += sub('3.1  Ayudas y subvenciones aplicables')
    s.append(body(
        'Se identifican cuatro programas compatibles con el perfil del proyecto: joven autónomo, '
        'primer año, sector TIC. La tarifa plana de RETA y el Kit Digital son compatibles entre '
        'sí y no requieren esperar ingresos para solicitarlos; el préstamo ENISA se solicita '
        'con las cuentas del primer trimestre disponibles. En conjunto, estas ayudas reducen '
        'la aportación de capital propio inicial en aproximadamente 8.500 €.'
    ))
    ay_rows = [
        [ph('Programa'), ph('Organismo'), ph('Tipo'), ph('Importe orientativo')],
        [p('Tarifa plana RETA'), p('Seguridad Social'), p('Reducción de cuota'), p('2.500 € (12 meses)')],
        [p('Kit Digital — Segmento III'), p('Red.es / MINCOTUR'), p('Bono no reembolsable'), p('Hasta 6.000 €')],
        [p('ENISA Jóvenes Emprendedores'), p('ENISA'), p('Préstamo participativo'), p('25.000–75.000 €')],
        [p('Cheque Innovación CCAA'), p('Junta autonómica'), p('Subvención puntual'), p('3.000–15.000 €')],
    ]
    s.append(tbl(ay_rows, [4.5*cm, 3.5*cm, 3.5*cm, CW - 11.5*cm]))

    s += sub('3.2  Presupuesto')
    s.append(body(
        'La inversión inicial de 8.810 € cubre el hardware de desarrollo (PC, periféricos, '
        'Echo Dot para pruebas de la skill), las licencias de software necesarias durante el '
        'desarrollo (IDEs, ofimática), la provisión de servicios cloud para el año 1 y un '
        'colchón de capital de trabajo para los tres primeros meses sin facturación. La mayor '
        'parte puede financiarse con el ahorro de la tarifa plana de RETA y el bono Kit Digital.'
    ))
    inv_rows = [
        [ph('Concepto'), ph('Importe'), ph('Financiado por')],
        [p('Hardware (PC, periféricos, Echo Dot)'), p('1.860 €'), p('Aportación propia')],
        [p('Software y licencias anuales'), p('720 €'), p('Aportación propia')],
        [p('Servicios cloud — provisión año 1'), p('480 €'), p('Kit Digital')],
        [p('Marketing y dominios'), p('350 €'), p('Kit Digital')],
        [p('Capital de trabajo — 3 meses'), p('5.400 €'), p('ENISA + ahorro RETA')],
        [p('<b>TOTAL</b>'), p('<b>8.810 €</b>'), p('—')],
    ]
    s.append(tbl(inv_rows, [8*cm, 2.5*cm, CW - 10.5*cm]))
    s.append(sp(6))
    s.append(body(
        'El coste de desarrollo se estima en 380 horas-persona a 30 €/h (tarifa de mercado '
        'para perfil junior DAW, calculada a partir de coste empresa real y horas productivas '
        'anuales). La fase de mayor carga es la ingesta y normalización de ingredientes, que '
        'concentra 150 de las 380 horas por la complejidad lingüística del dominio culinario '
        'español. El desglose completo, el cálculo de la tarifa horaria y el análisis de '
        'amortización de activos se recogen en el entregable del Plan de Intervención.'
    ))
    dev_rows = [
        [ph('Bloque'), ph('Horas'), ph('Coste')],
        [p('Análisis, diseño y setup entorno AWS'), p('50'), p('1.500 €')],
        [p('Pipeline de ingesta Cookidoo + normalización + tests'), p('150'), p('4.500 €')],
        [p('Motor de matching SQL + Backend FastAPI'), p('75'), p('2.250 €')],
        [p('Skill Alexa + Lambda Node.js + integración Cookidoo'), p('75'), p('2.250 €')],
        [p('Pruebas, iteración y documentación'), p('30'), p('900 €')],
        [p('<b>TOTAL</b>'), p('<b>380</b>'), p('<b>11.400 €</b>')],
    ]
    s.append(tbl(dev_rows, [9*cm, 2*cm, CW - 11*cm]))

    s += sub('3.2b  Fidelización y conveniencia de retener clientes')
    s.append(body(
        'En un modelo freemium con churn mensual del 10 %, la fidelización es el determinante '
        'principal de la rentabilidad. Estudios de Bain & Company y HubSpot (2024) cifran que '
        'captar un cliente nuevo cuesta entre 5 y 7 veces más que retener uno existente. '
        'Para Thermovoz, con un ARPU neto de 1,39 €/mes (1,99 € × 70 % share Amazon), '
        'reducir el churn del 10 % al 7 % alarga la vida media del cliente de 10 a 14 meses '
        'y hace positivo el ROI a partir de 200 suscriptores activos.'
    ))
    fid_rows = [
        [ph('Acción de fidelización'), ph('Coste anual est.'), ph('Impacto esperado')],
        [p('Newsletter mensual con novedades del catálogo'), p('180 €'), p('Reduce el churn ~2 p.p.')],
        [p('Programa de referidos: mes gratis por amigo'), p('420 €'), p('Captación orgánica adicional')],
        [p('Recetas exclusivas para suscriptores Premium'), p('360 €'), p('Justifica el precio del plan')],
        [p('Soporte por correo < 24 h + descuento anual 20 %'), p('0 €'), p('Eleva NPS y favorece el cobro anticipado')],
        [p('<b>TOTAL</b>'), p('<b>960 €/año</b>'), p('ROI positivo con > 200 suscriptores')],
    ]
    s.append(tbl(fid_rows, [7*cm, 2.5*cm, CW - 9.5*cm]))
    s.append(sp(4))
    s.append(body(
        'La amortización de los activos fijos sigue las tablas oficiales de la AEAT: '
        '4 años para el equipo informático (25 % anual) y 3 años para el software de '
        'productividad (33 % anual). Con una cartera de tres proyectos activos, el gasto '
        'imputable a Thermovoz en el año 1 asciende a 235 €, lo que tiene un impacto '
        'mínimo en la cuenta de resultados.'
    ))

    s += sub('3.3  Plan de proyecto — Diagrama de Gantt')
    s.append(body(
        'El proyecto se organiza en 9 tareas distribuidas en 5 fases, con inicio el 20 de marzo '
        'de 2026 y defensa la semana del 25 de mayo: 10 semanas naturales y 9 efectivas de '
        'trabajo. Las dependencias críticas son: T3 (ingesta) debe completarse antes de T4 '
        '(normalización), que a su vez alimenta T5 (motor SQL); T6 (Alexa + Lambda) puede '
        'iniciarse antes de que T5 esté completamente terminado, trabajando con un subconjunto '
        'del catálogo. La documentación (T8) es transversal a todo el proyecto.'
    ))
    s.append(sp(6))
    s.append(fig5_gantt())
    s.append(sp(4))
    s.append(cap('Figura 5 — Gantt: 9 tareas en 5 fases. Kickoff 20-mar-2026, defensa 25-may-2026.'))
    s.append(body(
        'Con el plan de proyecto definido, la siguiente sección desarrolla las decisiones de '
        'diseño técnico que sustentan esa planificación.'
    ))
    return s


# ── Sección 4 ──────────────────────────────────────────────────────────────────

def _s4():
    s = sec('4. Diseño del Proyecto. Estructura Tecnológica')

    # 4.1
    s += sub('4.1  Definición de la solución y arquitectura')
    s.append(body(
        'Thermovoz se estructura como un sistema de microservicios desacoplados desplegados '
        'completamente en AWS. La elección de una arquitectura <i>serverless</i> (Lambda + '
        'API Gateway) responde al perfil de carga del sistema: consultas puntuales e '
        'impredecibles, con periodos de inactividad entre peticiones. El pago por invocación '
        'hace que el coste en producción sea prácticamente cero para el volumen de uso de un '
        'prototipo académico, mientras que la escalabilidad horizontal automática resuelve '
        'los picos de demanda sin intervención operativa.'
    ))
    s.append(sp(6))
    s.append(fig1_aws())
    s.append(sp(4))
    s.append(cap(
        'Figura 1 — Arquitectura AWS: Alexa Skill → Lambda Node.js → API Gateway → '
        'Lambda Python (FastAPI+Mangum) → RDS PostgreSQL. SSM almacena los secretos.'
    ))
    s.append(sp(6))
    s.append(body(
        'La tabla siguiente describe la responsabilidad de cada capa. El código de las capas '
        'de proceso (normalización, matching, integración con Cookidoo) es idéntico en el '
        'entorno de desarrollo local (FastAPI + uvicorn + PostgreSQL) y en producción, gracias '
        'a Mangum, que actúa de adaptador entre el protocolo ASGI de FastAPI y el evento Lambda.'
    ))
    comp_rows = [
        [ph('Capa'), ph('Servicio AWS'), ph('Responsabilidad')],
        [p('Voz'), p('Alexa Skill'), p('Captura la frase libre del usuario con el intent SearchIngredients (slot AMAZON.SearchQuery) y gestiona el flujo conversacional multi-turno.')],
        [p('Orquestación'), p('Lambda Node.js 20'), p('Recibe el evento de Alexa, extrae el slot, llama al backend via API Gateway y construye la respuesta SSML.')],
        [p('API'), p('API Gateway HTTP'), p('Punto de entrada HTTPS público. Enruta todas las rutas (ANY /{proxy+}) a la Lambda backend.')],
        [p('Backend'), p('Lambda Python 3.12\n(FastAPI + Mangum)'), p('Normaliza ingredientes, ejecuta el matching SQL por tiers y gestiona la autenticación con Cookidoo.')],
        [p('Datos'), p('RDS PostgreSQL 17\n(db.t4g.micro)'), p('Catálogo de recetas e ingredientes. Extensión pg_trgm para similitud fuzzy. Single-AZ; ~13 €/mes.')],
        [p('Secretos'), p('SSM Parameter Store'), p('DATABASE_URL y credenciales de Cookidoo como SecureString cifrados con KMS. Lectura en cada cold start.')],
        [p('Observabilidad'), p('CloudWatch Logs'), p('Captura automática de stdout/stderr de ambas Lambdas. Retención de 30 días.')],
    ]
    s.append(tbl(comp_rows, [2.5*cm, 4*cm, CW - 6.5*cm]))

    # 4.2
    s += sub('4.2  Fases del proyecto y ciclo de vida')
    s.append(body(
        'El proyecto sigue un ciclo de vida iterativo-incremental dividido en tres fases. '
        'La <b>fase de diseño</b> comenzó con el levantamiento de requisitos y la definición '
        'de la arquitectura AWS: se eligió Lambda + Mangum frente a ECS Fargate por su coste '
        'prácticamente nulo a baja carga, y RDS db.t4g.micro frente a Aurora Serverless v2 '
        'porque el mínimo facturable de Aurora es más caro para volúmenes de consulta bajos. '
        'También en esta fase se diseñaron el esquema de la base de datos (schema.sql, '
        'migrate_001.sql, edges_seed.sql), el contrato JSON de los endpoints y el modelo '
        'de intents de Alexa con sus slots.'
    ))
    s.append(body(
        'La <b>fase de implementación</b> se inició con el pipeline de ingesta del catálogo '
        'y el normalizador de ingredientes, que son el núcleo del sistema. Sobre ese catálogo '
        'validado se construyó el motor de matching SQL y el servidor FastAPI, y finalmente '
        'la skill de Alexa con su función Lambda. Cada componente se desarrolló en local '
        '(Python + PostgreSQL + uvicorn) para iterar rápido, sin necesidad de desplegar a '
        'AWS en cada cambio; la equivalencia entre local y producción la garantiza Mangum.'
    ))
    s.append(body(
        'La <b>fase de pruebas</b> cubrió cuatro dimensiones: pruebas unitarias del normalizador '
        '(138 tests con pytest), pruebas de integración del backend contra el endpoint real de '
        'Cookidoo, pruebas funcionales de los 10 casos de uso definidos en la ERS (detallados '
        'en la sección 4.6), y medición de latencias en cada endpoint. Los resultados de esta '
        'fase se recogen en la sección 4.6.'
    ))

    # 4.3
    s += sub('4.3  Gestión de riesgos y actividades críticas')
    s.append(body(
        'Se identificaron siete riesgos relevantes agrupados en tres áreas. Los riesgos de '
        'dependencia externa son los de mayor impacto porque escapan al control del proyecto: '
        'Cookidoo puede modificar su API web sin aviso, lo que afectaría tanto a la ingesta '
        'como a la escritura de colecciones; la mitigación es mantener la lógica de ingesta '
        'completamente aislada en ingest.py y probarla periódicamente. Los riesgos operativos '
        '(token caducado, cold start largo, rate limiting) están mitigados en el código: '
        're-login automático con asyncio.Lock, provisioned concurrency opcional para eliminar '
        'el cold start, y semáforo de 5 peticiones simultáneas en la ingesta. El único riesgo '
        'legal —las credenciales de Cookidoo— se gestiona con SSM Parameter Store en producción '
        'y con .gitignore en desarrollo.'
    ))
    risk_rows = [
        [ph('Riesgo'), ph('Probabilidad'), ph('Impacto'), ph('Mitigación')],
        [p('Cookidoo cambia su API web'), p('Media'), p('Alto'), p('ingest.py aislado; tests periódicos del endpoint.')],
        [p('Rate limiting / IP bloqueada'), p('Media'), p('Medio'), p('Semáforo 5 req simultáneas + backoff exponencial.')],
        [p('Token Cookidoo caducado'), p('Alta'), p('Medio'), p('Re-login automático ante 401 con asyncio.Lock.')],
        [p('Lambda cold start > 8 s'), p('Baja'), p('Alto'), p('Provisioned concurrency = 1 (~5 €/mes extra) o warm-up cron.')],
        [p('Secretos expuestos en Git'), p('Baja'), p('Crítico'), p('SSM en producción; .gitignore en local.')],
        [p('Factura AWS inesperada'), p('Baja'), p('Medio'), p('Throttling en API Gateway + alarma CloudWatch > 10k req/hora.')],
        [p('Integración oficial Vorwerk-Alexa'), p('Baja'), p('Alto'), p('Estrategia de partnership con Vorwerk como plan de salida.')],
    ]
    s.append(tbl(risk_rows, [5*cm, 2.5*cm, 2*cm, CW - 9.5*cm]))

    # 4.4
    s += sub('4.4  Recursos: tecnología, herramientas y equipo')
    s.append(body(
        'El hardware de desarrollo consiste en un PC de sobremesa (Ryzen 7, 32 GB RAM, SSD '
        '1 TB), un Echo Dot 5ª generación para las pruebas de la skill de Alexa, y un '
        'dispositivo Thermomix TM6 para verificar que las recetas guardadas aparecen y '
        'funcionan correctamente. El stack de software se recoge en la siguiente tabla.'
    ))
    stack_rows = [
        [ph('Categoría'), ph('Tecnología'), ph('Detalle')],
        [p('Backend'), p('FastAPI 0.111 + Mangum 0.19'), p('Framework ASGI Python; Mangum adapta FastAPI al runtime Lambda.')],
        [p('Backend'), p('Python 3.12'), p('Runtime de la Lambda backend; compatible con todas las dependencias.')],
        [p('Base de datos'), p('RDS PostgreSQL 17 + pg_trgm'), p('Instancia db.t4g.micro. pg_trgm para similitud fuzzy en fallback ASR.')],
        [p('Driver BD'), p('psycopg[binary] 3.x'), p('Driver asíncrono; mantiene pool de conexiones entre invocaciones calientes.')],
        [p('Voz'), p('Alexa Skills Kit'), p('Intent SearchIngredients con slot AMAZON.SearchQuery (frase libre sin vocabulario fijo).')],
        [p('Voz'), p('AWS Lambda Node.js 20'), p('Handler de la skill; orquesta el flujo multi-turno con session attributes.')],
        [p('Infraestructura'), p('API Gateway HTTP API'), p('Endpoint público con throttling configurable.')],
        [p('Infraestructura'), p('SSM Parameter Store'), p('Almacenamiento cifrado de DATABASE_URL y credenciales Cookidoo.')],
        [p('Infraestructura'), p('CloudWatch Logs'), p('Logging centralizado de ambas Lambdas. Retención 30 días.')],
        [p('Integración'), p('cookidoo-api 0.16'), p('SDK Python para autenticación y escritura en colecciones Cookidoo.')],
        [p('Normalización'), p('normalize.py'), p('Canonicalización determinista por reglas; 10 etapas, 138 tests.')],
        [p('Testing'), p('pytest'), p('Suite de tests unitarios del normalizador.')],
    ]
    s.append(tbl(stack_rows, [2.8*cm, 5*cm, CW - 7.8*cm]))

    # 4.4b verificacion end-to-end
    s += sub('4.4b  Verificación end-to-end del sistema')
    s.append(body(
        'La verificación del sistema completo se realizó en tres fases sucesivas que permitieron '
        'aislar los problemas de cada capa antes de integrar la siguiente. En la primera fase '
        'se verificó la conectividad de la base de datos y el funcionamiento del motor de '
        'matching ejecutando el script de test aislado que llama directamente a los endpoints '
        'del backend local con datos reales. En la segunda fase se verificó la integración '
        'con Cookidoo mediante test_cookidoo_add.py, que ejecuta el flujo completo de '
        'autenticación, localización de la colección y escritura de una receta real, sin '
        'pasar por Alexa ni Lambda. Solo cuando estas dos fases pasaron se integró la capa '
        'de voz.'
    ))
    s.append(body(
        'La verificación final del sistema completo se realizó desde el simulador de Alexa '
        'en la Developer Console, que permite dictar frases en modo texto y observar tanto '
        'el JSON del evento enviado a Lambda como la respuesta SSML generada. El escenario '
        'de verificación siguió el flujo conversacional completo: dictar ingredientes, '
        'recibir las cinco opciones leídas por Alexa, elegir la segunda opción por ordinal, '
        'decir el nombre de la colección, y confirmar que la receta aparece en la cuenta '
        'real de Cookidoo en la web.'
    ))
    s.append(body(
        'La latencia end-to-end medida desde el simulador —que incluye el tiempo de '
        'procesamiento de Alexa, la invocación de Lambda Node.js, la llamada HTTPS al '
        'API Gateway, la ejecución de Lambda Python con el matching SQL y la devolución '
        'de la respuesta— fue de aproximadamente 700-900 ms en la primera petición del '
        'día (con la Lambda en estado de cold start) y de 300-500 ms en las peticiones '
        'siguientes con la Lambda caliente. Ambos valores están dentro del umbral de 8 s '
        'que impone Alexa, y el primero puede reducirse a menos de 200 ms adicionales '
        'con provisioned concurrency.'
    ))

    # 4.5
    s += sub('4.5  Concreción y planificación de la evaluación')
    s.append(body(
        'Los criterios de aceptación derivan directamente de los requisitos funcionales de la '
        'sección 2.4. El indicador central es la latencia: el endpoint /match-text debe '
        'responder en menos de 200 ms de media, y /save con Cookidoo en menos de 1 segundo '
        'con la sesión de login cacheada. El catálogo debe cubrir al menos 5.000 recetas en '
        'español con integridad referencial completa (cero huérfanos). El normalizador debe '
        'superar los tests de idempotencia sobre los strings reales de la base de datos.'
    ))
    s.append(sp(6))
    s.append(kpi_row([
        ('~165 ms',  '/match-text\nlatencia media',          TEAL),
        ('~700 ms',  '/save (login\ncacheado)',               BLUE),
        ('< 1 s',   'Objetivo RF-05\ncumplido',              GREEN_DARK),
        ('138/138',  'Tests normalizador\nidempotentes',      AMBER),
    ]))
    s.append(sp(4))
    s.append(cap('Figura 6 — Métricas de evaluación medidas en el prototipo.'))
    s.append(sp(6))
    s.append(body(
        'Se ejecutaron 10 casos de prueba cubriendo los escenarios principales. Todos '
        'pasaron satisfactoriamente. La tabla incluye el caso, el resultado esperado y el '
        'estado; las fichas detalladas de TC-02, TC-05, TC-07 y TC-09 se desarrollan '
        'al final de esta sección.'
    ))
    tc_rows = [
        [ph('ID'), ph('Caso de prueba'), ph('Resultado esperado'), ph('Estado')],
        *[[p(tid), p(name), p(exp), p('<font color="#1b5e20"><b>PASS</b></font>')] for tid, name, exp in [
            ('TC-01','Ingredientes exactos','Devuelve recetas con 100 % de ingredientes disponibles.'),
            ('TC-02','Sinónimo "palta"','Reconoce aguacate via edge variant_of.'),
            ('TC-03','Plural "tomates"','normalize.py lo canonicaliza a "tomate".'),
            ('TC-04','Ingrediente desconocido','Se registra en not_found; no silencia.'),
            ('TC-05','Typo de voz "harina de trico"','pg_trgm fallback encuentra "harina de trigo".'),
            ('TC-06','Guardar receta','POST /save persiste en colección Cookidoo.'),
            ('TC-07','Lista vacía de ingredientes','Devuelve 422 con mensaje claro.'),
            ('TC-08','Receta ya guardada','Cookidoo devuelve 409; el sistema lo maneja.'),
            ('TC-09','Re-login ante 401','Lambda renueva la sesión automáticamente.'),
            ('TC-10','Health check','GET /health → {"status":"ok"} < 50 ms.'),
        ]]
    ]
    s.append(tbl(tc_rows, [1.5*cm, 4.5*cm, 7.5*cm, 2*cm]))

    # 4.6
    s += sub('4.6  Definición y diseño de la documentación')
    s.append(body(
        'Este apartado desarrolla los puntos a–h de la guía del proyecto, aportando los '
        'diagramas y descripciones que permiten evaluar el sistema en sus dimensiones '
        'estructural, de datos, de despliegue y de comportamiento.'
    ))
    s += subsub('a) Estructura de la aplicación')
    s.append(body(
        'La aplicación se estructura en cinco capas con responsabilidades delimitadas, '
        'descritas en la tabla de la sección 4.1. La separación entre la capa de voz '
        '(Alexa + Lambda Node.js), la capa de proceso (API Gateway + Lambda Python) y '
        'el almacenamiento (RDS) permite evolucionar o sustituir cada componente de forma '
        'independiente. El único acoplamiento intencional es el contrato JSON de los '
        'endpoints, que es la interfaz entre la Lambda Node.js y el backend Python.'
    ))
    s += subsub('b) Diagrama de componentes')
    s.append(body(
        'El diagrama de la Figura 1 (sección 4.1) muestra el pipeline completo AWS. '
        'El diagrama de despliegue por capas se presenta a continuación:'
    ))
    s.append(sp(4))
    s.append(fig3_aws_swimlanes())
    s.append(sp(4))
    s.append(cap('Figura 3 — Swimlanes AWS: Capa de Voz / Capa de Proceso / Almacenamiento.'))
    s += subsub('c) Diseño de interfaces')
    s.append(body(
        'La skill de Alexa expone cinco intents. El principal es <i>SearchIngredients</i> con '
        'el slot <i>consulta</i> de tipo AMAZON.SearchQuery, que captura la frase libre del '
        'usuario sin necesidad de mantener un vocabulario de ingredientes en el modelo de Alexa '
        '— la tokenización y el matching viven en el backend. Los intents conversacionales '
        '(<i>ElegirRecetaIntent</i>, <i>ElegirColeccionIntent</i>, AMAZON.YesIntent, '
        'AMAZON.NoIntent) gestionan el flujo multi-turno para que el usuario elija la receta '
        'por ordinal y la colección de destino por nombre, manteniendo el estado en los '
        '<i>session attributes</i> de la sesión Alexa.'
    ))
    s.append(body(
        'La decisión de usar AMAZON.SearchQuery en lugar de un slot type personalizado con '
        'el catálogo de ingredientes es una de las más relevantes del proyecto: con un slot '
        'personalizado habría que mantener sincronizados el modelo de Alexa y la base de datos '
        'cada vez que se añade un ingrediente nuevo, lo que viola RNF-03. Con SearchQuery, '
        'Alexa captura la frase libre y la pasa tal cual al backend, que la tokeniza con el '
        'algoritmo greedy n-grama y la resuelve contra el catálogo en tiempo real. Esto '
        'permite añadir ingredientes a la BD sin redesplegar la skill.'
    ))
    s.append(body(
        'El contrato JSON entre la Lambda Node.js y el backend Python es el punto de '
        'acoplamiento más crítico del sistema. Cualquier cambio en el formato de respuesta '
        'del backend debe reflejarse en el handler de la Lambda. Para minimizar este riesgo, '
        'los campos opcionales (<i>saved</i>, <i>save_error</i>) se definen con valores por '
        'defecto que permiten que versiones antiguas de la Lambda sigan funcionando cuando '
        'el backend se actualiza. Las respuestas de Alexa se generan con SSML '
        '(<i>Speech Synthesis Markup Language</i>) con <i>prosody rate="85%"</i> para '
        'que la lectura de los títulos de recetas resulte más clara y natural.'
    ))
    ep_rows = [
        [ph('Endpoint'), ph('Método'), ph('Parámetros de entrada'), ph('Respuesta')],
        [p('/match-text'), p('POST'), p('{"text": str, "limit": int}'), p('{"query":[…], "results":[{title, url, score}]}')],
        [p('/save'), p('POST'), p('{"recipe_id": str, "collection_name": str, "create_if_missing": bool}'), p('{"saved": bool, "collection_id": str}')],
        [p('/collections'), p('GET'), p('—'), p('[{"id": str, "name": str}, …]')],
        [p('/health'), p('GET'), p('—'), p('{"status": "ok"}')],
    ]
    s.append(tbl(ep_rows, [3.5*cm, 1.8*cm, 5.5*cm, CW - 10.8*cm]))
    s += subsub('d) Diseño de la base de datos: E/R y modelo relacional')
    s.append(body(
        'La base de datos alberga cuatro tablas y una tabla de log. La tabla central '
        '<i>recipes</i> se vincula a <i>ingredients</i> a través de la tabla intermedia '
        '<i>recipe_ingredients</i> (clave compuesta: recipe_id + ingredient_id, con '
        'índice por ingredient_id para que las consultas de matching sean eficientes). '
        'Los sinónimos y variantes regionales no se almacenan como filas duplicadas en '
        '<i>ingredients</i> sino como aristas dirigidas en <i>ingredient_edges</i>, '
        'formando un grafo semántico ligero que el motor SQL recorre en una única CTE.'
    ))
    s.append(sp(4))
    if _FIGS_OK:
        s.append(fig2_er())
    else:
        s.append(_stub('Figura 2 — Diagrama E/R: recipes, ingredients, recipe_ingredients, ingredient_edges'))
    s.append(sp(4))
    s.append(cap('Figura 2 — Diagrama E/R con relaciones semánticas entre entidades.'))
    s.append(sp(4))
    fnbc_rows = [
        [ph('Tabla'), ph('Filas'), ph('Clave primaria'), ph('Descripción')],
        [p('recipes'),            p('5.219'),  p('id TEXT (cookidoo_id)'), p('Recetas en español. raw_json JSONB como data lake por fila.')],
        [p('ingredients'),        p('2.238'),  p('id SERIAL; name_normalized UNIQUE'), p('Ingredientes canonicalizados. Campo lemma_canonical tras migrate_001.')],
        [p('recipe_ingredients'), p('62.601'), p('(recipe_id, ingredient_id)'), p('Junction con quantity y unit. Índice por ingredient_id.')],
        [p('ingredient_edges'),   p('28'),     p('(parent_lemma, child_lemma)'), p('Grafo: variant_of (peso 0.6) y derived_from (peso 0.3).')],
        [p('not_found (log)'),    p('variable'),p('—'), p('Ingredientes no reconocidos. Nunca se silencian; se revisan periódicamente.')],
    ]
    s.append(tbl(fnbc_rows, [3.5*cm, 1.5*cm, 5.5*cm, CW - 10.5*cm]))
    s += subsub('e) Diagrama de despliegue')
    s.append(body(
        'El entorno de producción reside íntegramente en AWS, región eu-west-1 (Irlanda), '
        'elegida por su baja latencia desde España y por cumplir el RGPD al mantener los '
        'datos dentro de la Unión Europea. La Lambda backend y la Lambda de la skill se '
        'comunican a través de API Gateway con TLS 1.3. RDS no tiene acceso público en '
        'producción: acepta conexiones únicamente desde el Security Group de la Lambda '
        'backend (puerto 5432). El diagrama de swimlanes de la Figura 3 ilustra esta '
        'disposición por capas.'
    ))
    s.append(body(
        'La configuración de red sigue el principio de mínima exposición: '
        'dos Security Groups independientes (sg-lambda-backend y sg-rds) con una regla '
        'de entrada en sg-rds que solo permite el puerto 5432 desde sg-lambda-backend. '
        'La Lambda de la skill (Node.js) no tiene acceso directo a RDS; toda la lógica de '
        'base de datos pasa por el backend Python. Los secretos fluyen unidireccionalmente '
        'de SSM Parameter Store a las variables de entorno de cada Lambda en el arranque '
        '(cold start), sin exponerse en logs ni en respuestas HTTP.'
    ))
    s.append(body(
        'Para el entorno de desarrollo, el mismo código Python corre localmente con '
        'FastAPI + uvicorn apuntando a una instancia PostgreSQL local, lo que permite '
        'iterar sin coste de despliegue. La transición a producción consiste únicamente '
        'en cambiar la variable DATABASE_URL a la cadena de conexión de RDS; el resto '
        'del código es idéntico gracias a Mangum.'
    ))
    s.append(sp(4))
    puertos_rows = [
        [ph('Componente'), ph('Protocolo / Puerto'), ph('Configuración de acceso')],
        [p('API Gateway HTTP'), p('HTTPS 443'), p('Público. Throttling: 50 req/s steady, 100 req/s burst.')],
        [p('Lambda backend'), p('Invocación Lambda'), p('Solo desde API Gateway. IAM resource policy.')],
        [p('RDS PostgreSQL'), p('TCP 5432'), p('Solo desde sg-lambda-backend. No acceso público en producción.')],
        [p('SSM Parameter Store'), p('HTTPS 443'), p('Via endpoint de servicio AWS. IAM: solo ssm:GetParameter /thermomix/*.')],
        [p('CloudWatch Logs'), p('HTTPS 443'), p('Automático desde Lambda execution role.')],
    ]
    s.append(tbl(puertos_rows, [3.5*cm, 3.5*cm, CW - 7*cm]))
    s += subsub('f) Casos de uso')
    s.append(body(
        'El caso de uso principal (CU-01: consultar recetas) es el eje del sistema. '
        'El usuario dicta ingredientes, Alexa los captura como frase libre y los envía '
        'a Lambda, que llama al backend. El backend tokeniza la frase con el algoritmo '
        'greedy n-grama, canonicaliza cada ingrediente con el normalizador, ejecuta el '
        'matching SQL por tiers y devuelve las recetas posibles ordenadas por puntuación. '
        'El flujo de decisión se muestra en la Figura 4.'
    ))
    s.append(sp(4))
    if _FIGS_OK:
        s.append(fig4_flowchart_uc())
    else:
        s.append(_stub('Figura 4 — Flowchart caso de uso principal'))
    s.append(sp(4))
    s.append(cap('Figura 4 — Flowchart del caso de uso principal con rombo de decisión de matching.'))
    s.append(sp(6))
    s.append(body(
        'Los casos CU-02 (guardar receta), CU-03 (ingrediente no reconocido), CU-04 (sinónimo '
        'regional) y CU-05 (error ASR) completan la cobertura funcional. El flujo '
        'conversacional multi-turno que habilita CU-02 se ilustra en la Figura 8.'
    ))
    s.append(sp(4))
    s.append(fig8_multiturn())
    s.append(sp(4))
    s.append(cap(
        'Figura 8 — Flujo multi-turno: el usuario elige receta por ordinal y '
        'colección por nombre en pasos conversacionales consecutivos.'
    ))
    s += subsub('g) Pruebas detalladas (selección)')
    casos = [
        ('TC-02','06/05/2026 — Andrés Carrero Fraile — v1.0',
         'Usuario dice "palta, tomate y cebolla". El sistema debe reconocer "palta" como sinónimo de "aguacate" y devolver recetas con aguacate.',
         'El endpoint /match-text devuelve recetas con aguacate. El normalizador convierte "palta"→"aguacate" en la etapa token_aliases y el motor lo resuelve via edge variant_of. PASS.',
         'N/A — prueba superada.',
         'N/A.',
         'normalize.py (TOKEN_ALIASES), match_engine.py (CTE variant_of).'),
        ('TC-05','06/05/2026 — Andrés Carrero Fraile — v1.0',
         'El ASR transcribe "harina de trigo" como "harina de trico". El sistema debe recuperar el ingrediente correcto.',
         'pg_trgm devuelve similitud > 0,38 para "harina de trigo". El ingrediente queda reconocido. PASS.',
         'N/A — prueba superada. Si el umbral no cubriera el error, ajustar _TRGM_THRESHOLD.',
         'Ajustar _TRGM_THRESHOLD en match_engine.py.',
         'match_engine.py (_TRGM_THRESHOLD), RDS (índice pg_trgm).'),
        ('TC-09','06/05/2026 — Andrés Carrero Fraile — v1.0',
         'El token de sesión Cookidoo caduca con el proceso Lambda activo. La siguiente petición /save debe renovarlo de forma transparente.',
         'El sistema detecta CookidooAuthException, adquiere asyncio.Lock, hace re-login y reintenta. La receta se guarda. PASS.',
         'N/A — prueba superada.',
         'Si el re-login falla dos veces, devolver {"saved": false, "save_error": "auth"}.',
         'alexa_server.py (_conn_holder, _get_conn), asyncio.Lock.'),
    ]
    for caso in casos:
        tid, fecha, enunciado, eval_, causa, corr, areas = caso
        s.append(sp(4))
        s.append(Paragraph(f'<font color="#00695c"><b>{tid}</b></font>  <font color="#9e9e9e">{fecha}</font>',
                  ParagraphStyle('_ch', fontName='Helvetica-Bold', fontSize=9.5, leading=13,
                                 spaceBefore=4, spaceAfter=2, textColor=GRAY_DARK)))
        ficha = [
            [ph('Campo'), ph('Contenido')],
            [p('<b>Caso de prueba</b>'), p(enunciado)],
            [p('<b>Evaluación</b>'), p(eval_)],
            [p('<b>Causa posible de error</b>'), p(causa)],
            [p('<b>Posible corrección</b>'), p(corr)],
            [p('<b>Áreas afectadas</b>'), p(areas)],
        ]
        s.append(tbl(ficha, [4.5*cm, CW - 4.5*cm]))
    s += subsub('h) Herramientas SW y HW empleadas')
    s.append(body(
        'El stack tecnológico completo se recoge en la tabla de la sección 4.4. Las herramientas '
        'de hardware se describen en el mismo apartado.'
    ))

    # 4.6b coste AWS
    s += subsub('Coste del despliegue AWS')
    s.append(body(
        'Una de las ventajas del diseño serverless es la previsibilidad del coste. '
        'Con el volumen de uso de un prototipo académico o de una aplicación personal, '
        'los únicos componentes con coste real son RDS y, opcionalmente, el provisioned '
        'concurrency de Lambda. El resto opera dentro de las capas gratuitas permanentes '
        'de AWS, que no tienen fecha de expiración.'
    ))
    cost_rows = [
        [ph('Componente'), ph('Coste mensual'), ph('Observación')],
        [p('RDS db.t4g.micro Single-AZ'),    p('~13 €'), p('Gratis los primeros 12 meses con cuenta nueva (Free Tier).')],
        [p('Lambda backend (Python)'),        p('0 €'),   p('Free tier permanente: 1M invocaciones/mes + 400.000 GB-s.')],
        [p('Lambda skill (Node.js)'),         p('0 €'),   p('Ídem. Ambas Lambdas comparten el free tier.')],
        [p('API Gateway HTTP API'),           p('0 €'),   p('Free tier permanente: 1M peticiones/mes.')],
        [p('CloudWatch Logs (30 días ret.)'), p('<1 €'),  p('Depende del volumen de logs generados.')],
        [p('Provisioned concurrency Lambda'), p('~5 €'),  p('Opcional. Elimina el cold start de ~800 ms en la primera invocación del día.')],
        [p('Snapshot RDS automatizado'),      p('0 €'),   p('Los primeros 7 días de retención son gratuitos.')],
        [p('<b>TOTAL sin opt.</b>'),          p('<b>~14 €/mes</b>'), p('<b>0 € el primer año con Free Tier de RDS.</b>')],
    ]
    s.append(tbl(cost_rows, [5*cm, 2.5*cm, CW - 7.5*cm]))
    s.append(sp(4))
    s.append(body(
        'El coste es significativamente menor al de una alternativa con ECS Fargate '
        '(~25 €/mes solo por la tarea) o Aurora Serverless v2 (~30 €/mes por su ACU mínimo '
        'facturable). La elección de Lambda + RDS t4g.micro optimiza el coste para el '
        'patrón de uso previsto: consultas esporádicas y distribución temporal irregular, '
        'donde pagar por tiempo activo (Fargate/Aurora) penaliza frente a pagar por '
        'invocación (Lambda).'
    ))

    # 4.7
    s += sub('4.7  Decisiones de diseño clave')
    s.append(body(
        'Las cinco decisiones siguientes tuvieron el mayor impacto en la arquitectura del sistema. '
        'Cada una implicó descartar alternativas con pros evidentes; las razones del descarte '
        'se documentaron en el DIARIO_TFG.md para que sean reproducibles.'
    ))
    dec_rows = [
        [ph('Decisión'), ph('Alternativa descartada'), ph('Razón del descarte')],
        [p('AMAZON.SearchQuery para el slot de ingredientes'),
         p('Slot type custom con catálogo de ingredientes'),
         p('El slot custom duplicaría el vocabulario de la BD en el modelo de Alexa, rompiendo RNF-03. Con SearchQuery la tokenización vive en el backend, que accede a la BD en tiempo real.')],
        [p('Normalizador determinista por reglas'),
         p('LLM (Claude Haiku, Gemini Flash) como canonizador'),
         p('Los LLM son no-deterministas: la misma entrada puede producir lemas distintos en distintas llamadas, fragmentando el catálogo. Las reglas son 100 % reproducibles y testeables.')],
        [p('Lambda + Mangum frente a ECS Fargate'),
         p('ECS Fargate con uvicorn permanente'),
         p('Fargate cuesta ~25 €/mes con uso esporádico. Lambda es prácticamente gratuita para el volumen del TFG. El cold start de ~800 ms es asumible con provisioned concurrency.')],
        [p('Login Cookidoo cacheado por proceso (lazy)'),
         p('Login en cada invocación de /save'),
         p('El login Cookidoo cuesta ~1,5 s. Hacerlo en cada petición superaría el límite de 8 s de Alexa. La Lambda caliente reutiliza el handle de sesión mientras esté activa.')],
        [p('BD como única fuente de verdad del vocabulario'),
         p('Listas estáticas en Lambda o en el modelo de Alexa'),
         p('Centralizar en RDS permite actualizar el vocabulario sin redesplegar ninguna Lambda. Los ingredientes no reconocidos van a not_found y se investigan, nunca se silencian.')],
    ]
    s.append(tbl(dec_rows, [4.5*cm, 4*cm, CW - 8.5*cm]))
    return s


def _s4_tecnico():
    """Detalle técnico: normalizador e ingesta."""
    s = []
    s += sub('4.8  Normalización de ingredientes')
    s.append(body(
        'El módulo normalize.py es el componente más crítico del sistema: un error de '
        'canonicalización hace que un ingrediente válido no sea reconocido. Se optó por '
        'un enfoque determinista basado en reglas porque garantiza que la misma entrada '
        'siempre produce el mismo lema, lo que es imprescindible para construir un índice '
        'coherente en la base de datos. La función <i>canonicalize(raw)</i> aplica '
        'diez etapas en secuencia:'
    ))
    etapas_rows = [
        [ph('#'), ph('Etapa'), ph('Qué hace')],
        [p('1'), p('preclean'), p('Lowercase, eliminación de tildes, paréntesis y sustitución de coma por espacio.')],
        [p('2'), p('token_aliases'), p('Regionalismos LatAm→ES: palta→aguacate, papa→patata, jugo→zumo.')],
        [p('3'), p('leading_quantifiers'), p('Elimina cuantificadores iniciales ("dientes de", "cucharadas de") de forma iterativa.')],
        [p('4'), p('leading_fillers'), p('Elimina preposiciones iniciales (de/del/con/sin/para). Iterativo para cubrir frases anidadas.')],
        [p('5'), p('compound_pre'), p('Si la cadena empieza por un compuesto registrado (p.ej. "caldo de pollo"), lo preserva entero.')],
        [p('6'), p('singularize'), p('Plural → singular token a token, con excepciones explícitas (nueces→nuez).')],
        [p('7'), p('compound_post'), p('Re-verifica compuestos tras singularizar (tomates secos → tomate seco).')],
        [p('8'), p('cut_prefix'), p('Elimina cortes de carne/pescado ("pechuga de", "filete de", "lomo de") de forma iterativa.')],
        [p('9'), p('trailing_mods'), p('Elimina adjetivos de preparación ("picado", "rallado", "sin piel ni hueso").')],
        [p('10'), p('final_alias'), p('Correcciones residuales via FINAL_ALIAS_MAP ("mostaza dijon"→"mostaza de dijon").')],
    ]
    s.append(tbl(etapas_rows, [0.8*cm, 3.5*cm, CW - 4.3*cm]))
    s.append(sp(4))
    s.append(body(
        'Ejecutado sobre los 2.238 ingredientes reales de la base de datos, el normalizador '
        'reduce el vocabulario en un 40 %, agrupando variantes de forma correcta: las 246 '
        'variantes ortográficas de "sal" convergen en un único lema, las 6 variantes de '
        '"aceite de oliva" en otro, mientras que "tomate", "tomate cherry" y "tomate seco" '
        'permanecen como lemas distintos, lo que es el comportamiento correcto. '
        'Los 138 tests unitarios de pytest verifican idempotencia, regionalismos, '
        'compuestos, cuantificadores, plurales irregulares y casos límite documentados '
        'durante el desarrollo.'
    ))
    s.append(body(
        'El motor de matching SQL implementado en match_engine.py consulta el catálogo '
        'en tres niveles de confianza más un fallback. El diagrama siguiente muestra los cuatro '
        'tiers y su peso en el score de la receta resultante:'
    ))
    s.append(sp(4))
    s.append(fig7_tiers())
    s.append(sp(4))
    s.append(cap(
        'Figura 7 — Tiers de matching: exacto (1.0), variante regional (0.6), '
        'derivado (0.3) y fallback pg_trgm para errores de pronunciación.'
    ))

    s += sub('4.9  Pipeline de ingesta del catálogo')
    s.append(body(
        'El pipeline de ingesta (ingest.py) descarga el catálogo de Cookidoo en tres fases '
        'diseñadas para ser resilientes ante errores y cortables en cualquier punto sin '
        'perder el trabajo realizado.'
    ))
    s.append(body(
        '<b>Fase 1 — Descubrimiento de IDs sin login.</b> Se consulta el endpoint público '
        '<i>cookidoo.es/search/es-ES?context=recipes&query={TERM}&page={N}</i> con ~240 '
        'queries hispano-específicas (platos regionales, ingredientes ibéricos, técnicas '
        'culinarias) en paralelo (semáforo de 5 peticiones). Los IDs se deduplichan y se '
        'filtran antes de pasar a la fase 2.'
    ))
    s.append(body(
        '<b>Fase 2 — Descarga de detalles con sesión autenticada.</b> El endpoint público '
        'de búsqueda devuelve una cola paneuropea: en un sondeo sobre 50 IDs nuevos, solo '
        'el 10 % eran recetas en español. Por eso se filtra por <i>language=="es"</i> en el '
        'JSON raw de cada receta antes de parsearla. La autenticación usa el SDK '
        'cookidoo-api con SPAIN_LOCALE; el token se renueva automáticamente ante 401 con '
        'un asyncio.Lock para evitar logins concurrentes.'
    ))
    s.append(body(
        '<b>Fase 3 — Persistencia por lotes con SAVEPOINT.</b> Cada receta se persiste con '
        'upsert (INSERT … ON CONFLICT DO UPDATE) y la tabla junction recipe_ingredients se '
        'repuebla con DELETE + re-insert. Los commits se hacen cada 25 recetas '
        '(--batch-size configurable): si la corrida cae a las 5 horas, no se pierde lo '
        'descargado. Un SAVEPOINT por receta aísla los errores de persistencia individuales '
        'sin abortar el lote completo. El flag --skip-existing precarga los IDs ya '
        'descargados y los omite en la fase 2, haciendo las corridas de actualización '
        'hasta 10 veces más rápidas.'
    ))
    idioma_rows = [
        [ph('Idioma'), ph('Recetas (n)'), ph('Porcentaje')],
        [p('Rumano (ro)'), p('16'), p('32 %')],
        [p('Inglés (en)'), p('8'), p('16 %')],
        [p('Alemán (de)'), p('7'), p('14 %')],
        [p('Polaco (pl)'), p('7'), p('14 %')],
        [p('Español (es)'), p('5'), p('10 %')],
        [p('Francés (fr)'), p('3'), p('6 %')],
        [p('Portugués (pt)'), p('2'), p('4 %')],
    ]
    s.append(sp(4))
    s.append(body(
        '<i>Hallazgo relevante</i>: el endpoint <i>cookidoo.es/search/es-ES</i> filtra por '
        '<b>mercado Iberia</b>, no por idioma. El sondeo sobre 50 IDs nuevos arrojó la '
        'siguiente distribución de idiomas, que motivó el rediseño de las queries de '
        'descubrimiento con foco hispano-específico:'
    ))
    s.append(tbl(idioma_rows, [4*cm, 3*cm, CW - 7*cm]))
    s.append(sp(4))
    s.append(body(
        'Tras ese hallazgo se reescribió VARIETY_QUERIES con ~240 términos (frente a los 30 '
        'iniciales) centrados en platos regionales españoles, ingredientes ibéricos y técnicas '
        'culinarias específicas. El ratio de recetas en español subió del 10 % al 61 % en '
        'las queries hispanas, permitiendo poblar el catálogo de forma eficiente.'
    ))

    s += sub('4.9b  Evaluación de la ingesta y calidad del catálogo')
    s.append(body(
        'La calidad del catálogo es una dimensión crítica que va más allá de las pruebas '
        'funcionales: un catálogo con huérfanos, duplicados o ingredientes mal normalizados '
        'produce resultados incorrectos que el usuario no puede distinguir de resultados '
        'correctos. Se definieron cuatro indicadores de calidad del catálogo y se verificaron '
        'después de cada corrida de ingesta:'
    ))
    cat_rows = [
        [ph('Indicador'), ph('Verificación SQL'), ph('Resultado esperado')],
        [p('Integridad referencial'), p('SELECT COUNT(*) FROM recipe_ingredients ri LEFT JOIN recipes r ON r.id = ri.recipe_id WHERE r.id IS NULL'), p('0 huérfanos')],
        [p('Cobertura de idioma'), p("SELECT COUNT(*) FROM recipes WHERE language != 'es'"), p('0 recetas no ES')],
        [p('Ingredientes sin lema'), p('SELECT COUNT(*) FROM ingredients WHERE lemma_canonical IS NULL OR lemma_canonical = \'\''), p('0 filas vacías')],
        [p('Distribución de ingredientes'), p('SELECT AVG(cnt) FROM (SELECT recipe_id, COUNT(*) cnt FROM recipe_ingredients GROUP BY recipe_id) t'), p('Media ~12 ingredientes/receta')],
    ]
    s.append(tbl(cat_rows, [3.5*cm, 7.5*cm, CW - 11*cm]))
    s.append(sp(4))
    s.append(body(
        'Al cierre del proyecto, los cuatro indicadores estaban en verde. La distribución '
        'de ingredientes por receta mostró una media de 12,6 con un mínimo de 1 y un '
        'máximo de 40, consistente con el rango habitual de las recetas Cookidoo. '
        'Las 23 recetas con menos de 3 ingredientes fueron revisadas manualmente y '
        'resultaron ser recetas de bebidas o guarniciones, no errores de ingesta.'
    ))

    s += sub('4.10  Seguridad y cumplimiento normativo')
    s.append(body(
        'La gestión de secretos sigue el principio de cero exposición: las credenciales de '
        'Cookidoo y la cadena de conexión a RDS se almacenan en AWS SSM Parameter Store como '
        'SecureString cifrados con KMS, y la Lambda los lee en cada cold start con una '
        'política IAM de mínimo privilegio (solo ssm:GetParameter sobre el prefijo '
        '/thermomix/*). En el entorno de desarrollo local, las mismas variables van en un '
        'fichero .env ignorado por git. El repositorio nunca ha contenido credenciales ni '
        'las contendrá: .gitignore y el historial de commits están limpios.'
    ))
    s.append(body(
        'Desde el punto de vista del RGPD, el sistema maneja datos personales mínimos: solo '
        'las credenciales de Cookidoo del usuario (necesarias para autenticar la sesión) y '
        'el historial de ingredientes de cada consulta, que es efímero —las sesiones de '
        'Alexa expiran en 30 minutos y no se persiste ningún log de ingredientes por usuario. '
        'La comunicación entre todos los componentes se realiza sobre TLS 1.3 (HTTPS). '
        'En producción, RDS no tiene acceso público: solo el Security Group de la Lambda '
        'backend puede alcanzar el puerto 5432.'
    ))
    return s


# ── Sección 5 ──────────────────────────────────────────────────────────────────

def _s5():
    s = sec('5. Conclusiones y Trabajo Futuro')
    s += sub('5.1  Logros alcanzados')
    s.append(body(
        'El prototipo funcional de Thermovoz cumple todos los requisitos de la ERS. '
        'Al cierre del proyecto (06/05/2026), el catálogo en RDS contiene '
        '<b>5.219 recetas</b> en español, <b>2.238 ingredientes</b> canonicalizados, '
        '<b>62.601 enlaces</b> receta-ingrediente y 28 aristas de sinónimos, con '
        'integridad referencial completa (cero huérfanos). La latencia media del endpoint '
        'principal es de <b>~165 ms</b>, muy por debajo del objetivo de 1 segundo del '
        'RF-05, y los 138 tests unitarios del normalizador pasan de forma idempotente '
        'sobre los strings reales de la base de datos.'
    ))
    s.append(body(
        'Más allá de las cifras, el proyecto demuestra que una arquitectura serverless '
        'en AWS —Lambda + API Gateway + RDS— puede soportar un asistente de voz real '
        'con latencias de respuesta competitivas y un coste de operación de aproximadamente '
        '14 €/mes. El flujo conversacional multi-turno implementado en la fase final '
        '—que permite elegir la receta por número ordinal y la colección de destino por '
        'nombre, en pasos consecutivos de voz— supera en usabilidad al diseño inicial '
        'de un único turno de pregunta-respuesta.'
    ))
    s += sub('5.2  Limitaciones conocidas')
    s.append(body(
        'El sistema es single-user: las credenciales de Cookidoo están en SSM Parameter '
        'Store a nombre del desarrollador, por lo que en su estado actual solo puede '
        'operar con una cuenta de Cookidoo. Un despliegue multi-usuario requeriría '
        'implementar el flujo de account linking de Alexa para que cada usuario autentique '
        'su propia cuenta mediante OAuth. La ingesta del catálogo tampoco está automatizada '
        'en producción: sin NAT Gateway (se descartó por coste), la Lambda no puede llamar '
        'a Cookidoo, así que ingest.py se ejecuta manualmente desde el equipo de desarrollo '
        'apuntando al RDS. Por último, la dependencia de la API no oficial de Cookidoo '
        'implica que un cambio en el backend de Vorwerk podría requerir adaptar tanto '
        'la autenticación como el pipeline de ingesta.'
    ))
    s += sub('5.3  Reflexión sobre el proceso de aprendizaje')
    s.append(body(
        'Más allá de los entregables técnicos, el proyecto ha supuesto un recorrido de '
        'aprendizaje en varias dimensiones que merecen reflexión. La primera es el diseño '
        'de sistemas distribuidos: las dificultades encontradas al integrar Alexa, Lambda, '
        'API Gateway y RDS pusieron de manifiesto que en arquitecturas de múltiples capas '
        'los problemas de diagnóstico son cualitativamente distintos a los de una aplicación '
        'monolítica —el fallo puede estar en el contrato entre capas, en la configuración '
        'de red, en la codificación de caracteres o en el estado de la sesión—, y que la '
        'observabilidad (CloudWatch, /health, tabla not_found) no es un extra sino una '
        'necesidad desde el primer día.'
    ))
    s.append(body(
        'La segunda dimensión es el diseño lingüístico del normalizador. Trabajar con '
        'vocabulario culinario español pone de relieve la riqueza y la ambigüedad del '
        'lenguaje: "patata" y "papa" son el mismo ingrediente, "tomate" y "tomate cherry" '
        'no lo son, "caldo de pollo" no debe descomponerse en "caldo" y "pollo", y '
        '"pechuga de pollo" debe reducirse a "pollo" pero no a "pechuga". El enfoque '
        'determinista por reglas permite documentar explícitamente cada una de estas '
        'decisiones, y los 138 tests garantizan que una corrección en un caso límite no '
        'rompe el comportamiento de los anteriores. Esta experiencia refuerza la conclusión '
        'de que en dominios acotados y bien definidos, las reglas explícitas tienen '
        'ventajas prácticas claras frente a los modelos estadísticos.'
    ))
    s += sub('5.4  Trabajo futuro')
    s.append(body(
        'Las seis líneas de trabajo futuro más relevantes son: '
        '(1) <b>Multi-usuario con account linking</b>: integrar el flujo OAuth de Alexa '
        'con Cookidoo para que cada usuario autentique su propia cuenta. '
        '(2) <b>Automatización de la ingesta</b>: añadir NAT Gateway a la VPC y programar '
        'ingest.py como Lambda con EventBridge Scheduler (cron diario a las 04:00 UTC). '
        '(3) <b>Normalizador con embeddings</b>: evaluar pgvector + embeddings para '
        'resolver la asimetría semántica que las reglas no cubren. '
        '(4) <b>Partnership formal con Vorwerk</b>: presentar Thermovoz como propuesta de '
        'integración oficial para eliminar el riesgo legal de la API no oficial. '
        '(5) <b>Dispositivos Alexa con pantalla</b>: añadir soporte visual (Echo Show) '
        'para mostrar la imagen de la receta y el listado de ingredientes. '
        '(6) <b>Internacionalización</b>: ampliar el catálogo con queries específicas de '
        'LatAm y ajustar el normalizador para cubrir más regionalismos del español americano.'
    ))
    return s


# ── Sección 6 ──────────────────────────────────────────────────────────────────

def _s6():
    s = sec('6. Bibliografía y Referencias')
    s += sub('Documentación técnica oficial')
    for ref in [
        'Amazon Web Services. <i>Alexa Skills Kit — Developer Documentation</i>. '
         'https://developer.amazon.com/en-US/alexa/alexa-skills-kit (consultado mayo 2026).',
        'Amazon Web Services. <i>AWS Lambda Developer Guide</i>. '
         'https://docs.aws.amazon.com/lambda/ (consultado mayo 2026).',
        'Amazon Web Services. <i>Amazon API Gateway Developer Guide — HTTP API</i>. '
         'https://docs.aws.amazon.com/apigateway/ (consultado mayo 2026).',
        'Amazon Web Services. <i>Amazon RDS for PostgreSQL</i>. '
         'https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_PostgreSQL.html (consultado mayo 2026).',
        'FastAPI. <i>FastAPI Documentation</i>. https://fastapi.tiangolo.com (consultado mayo 2026).',
        'Mangum. <i>Mangum — ASGI adapter for AWS Lambda</i>. https://mangum.io (consultado mayo 2026).',
        'PostgreSQL Global Development Group. <i>PostgreSQL 17 — pg_trgm</i>. '
         'https://www.postgresql.org/docs/17/pgtrgm.html (consultado mayo 2026).',
        'Psycopg. <i>Psycopg 3 Documentation</i>. https://www.psycopg.org/psycopg3/docs/ (consultado mayo 2026).',
        'Cookidoo. <i>Plataforma oficial de recetas Thermomix</i>. https://cookidoo.es (consultado mayo 2026).',
    ]:
        s.append(blt(ref)); s.append(sp(2))
    s += sub('Estudios y referencias de mercado')
    for ref in [
        'Vorwerk. <i>Informe anual de ventas Thermomix 2025</i>. Datos citados en prensa sectorial.',
        'Statista. <i>Smart Home market revenue in Europe 2025</i>. https://www.statista.com (mayo 2026).',
        'Bain & Company. <i>Customer Loyalty in Service Industries</i>. Boston, 2023.',
        'HubSpot. <i>The State of Customer Service 2024</i>. '
         'https://www.hubspot.com/state-of-service (mayo 2026).',
        'IDC / Statista. <i>Smart Speaker penetration in Spain 2024</i>. Statista.com, 2024.',
    ]:
        s.append(blt(ref)); s.append(sp(2))
    s += sub('Marco legal y normativa')
    for ref in [
        'Reglamento (UE) 2016/679 del Parlamento Europeo y del Consejo (RGPD). '
         'Diario Oficial de la Unión Europea, 4 de mayo de 2016.',
        'Ley 31/1995, de 8 de noviembre, de Prevención de Riesgos Laborales. '
         'BOE núm. 269, 10 de noviembre de 1995. Artículo 24.',
        'Agencia Estatal de Administración Tributaria. '
         '<i>Tablas de amortización</i>. https://www.agenciatributaria.es (mayo 2026).',
        'Ministerio de Asuntos Económicos y Transformación Digital. '
         '<i>Kit Digital — Bases reguladoras</i>. BOE, 2022.',
    ]:
        s.append(blt(ref)); s.append(sp(2))
    return s


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = TFGDoc(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=LM, rightMargin=RM,
        topMargin=TM,  bottomMargin=BM,
        title='Andrés Carrero Fraile - TFG - Thermovoz',
        author='Andrés Carrero Fraile',
        subject='Trabajo Fin de Grado — Thermovoz',
    )

    toc = TableOfContents()
    story = []
    story += _portada()
    story += _indice(toc)
    story += _s0()
    story += _s1()
    story += _s2()
    story += _s2_mercado()
    story.append(pb())
    story += _s3()
    story.append(pb())
    story += _s4()
    story += _s4_tecnico()
    story.append(pb())
    story += _s5()
    story += _s6()

    doc.multiBuild(story)
    pages = len(__import__('pypdf').PdfReader(str(OUTPUT)).pages)
    print(f'[OK] PDF generado: {OUTPUT}')
    print(f'[OK] Páginas totales: {pages}')


if __name__ == '__main__':
    main()
