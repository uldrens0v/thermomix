"""Genera Plan_Intervencion_Thermovoz.pdf - Planificacion de la intervencion.

Cubre los apartados 3, 3.1, 3.2 y 3.3 de la Guia del Proyecto Intermodular.
"""
from __future__ import annotations

import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
from PIL import Image as PILImage

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ================================================================
# Paleta y constantes
# ================================================================
PRIMARY = "#1F4E79"
PRIMARY_LIGHT = "#3F77B3"
ACCENT = "#E07A1F"
ACCENT_LIGHT = "#F4A861"
GREEN = "#3F8E3F"
RED = "#C0392B"
PURPLE = "#7C3AED"
TEAL = "#0E7490"
GRAY = "#6B7280"
GRAY_DARK = "#2F3640"
LIGHT_BG = "#EEF2F7"
SOFT_GRAY = "#D0D7DE"
INK = "#1A1A1A"

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm
CONTENT_W = PAGE_W - 2 * MARGIN
CHART_W_CM = 16.0

OUTPUT = Path(__file__).parent / "Plan_Intervencion_Thermovoz.pdf"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": GRAY_DARK,
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "grid.color": GRAY,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "legend.frameon": False,
})


# ================================================================
# Helpers
# ================================================================

def fmt_eur(x, decimals=0):
    if decimals == 0:
        s = f"{x:,.0f}"
    else:
        s = f"{x:,.{decimals}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def save_chart(fig, name, tmpdir):
    path = tmpdir / f"{name}.png"
    fig.savefig(path, dpi=170, bbox_inches="tight", facecolor="white", pad_inches=0.25)
    plt.close(fig)
    return path


def chart_flowable(path, width_cm=CHART_W_CM):
    with PILImage.open(path) as im:
        w_px, h_px = im.size
    aspect = h_px / w_px
    w = width_cm * cm
    h = w * aspect
    return Image(str(path), width=w, height=h)


# Margen estandar antes/despues de bloques visuales
GAP_S = Spacer(1, 0.30 * cm)
GAP_M = Spacer(1, 0.45 * cm)
GAP_L = Spacer(1, 0.70 * cm)


# ================================================================
# Estilos Paragraph
# ================================================================
_styles = getSampleStyleSheet()

S_TITLE = ParagraphStyle("title", parent=_styles["Title"],
    fontName="Helvetica-Bold", fontSize=24, leading=30,
    textColor=colors.white, alignment=TA_LEFT, spaceAfter=8)
S_SUBTITLE = ParagraphStyle("subtitle", parent=_styles["Normal"],
    fontName="Helvetica", fontSize=14, leading=18,
    textColor=colors.white, alignment=TA_LEFT, spaceAfter=20)
S_COVER_META = ParagraphStyle("covermeta", parent=_styles["Normal"],
    fontName="Helvetica", fontSize=10.5, leading=15,
    textColor=colors.HexColor(GRAY_DARK), alignment=TA_LEFT)
S_H1 = ParagraphStyle("h1", parent=_styles["Heading1"],
    fontName="Helvetica-Bold", fontSize=17, leading=22,
    textColor=colors.HexColor(PRIMARY),
    spaceBefore=4, spaceAfter=10, keepWithNext=True)
S_H2 = ParagraphStyle("h2", parent=_styles["Heading2"],
    fontName="Helvetica-Bold", fontSize=12.5, leading=16,
    textColor=colors.HexColor(PRIMARY),
    spaceBefore=14, spaceAfter=6, keepWithNext=True)
S_BODY = ParagraphStyle("body", parent=_styles["Normal"],
    fontName="Helvetica", fontSize=10.5, leading=14.5,
    textColor=colors.HexColor(INK), alignment=TA_JUSTIFY, spaceAfter=4)
S_CAPTION = ParagraphStyle("caption", parent=_styles["Normal"],
    fontName="Helvetica-Oblique", fontSize=9, leading=12,
    textColor=colors.HexColor(GRAY), alignment=TA_CENTER,
    spaceBefore=6, spaceAfter=10)
S_TABLE_H = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9.5, leading=12,
    textColor=colors.white, alignment=TA_CENTER)
S_TABLE_B = ParagraphStyle("tb", fontName="Helvetica", fontSize=9.5, leading=12,
    textColor=colors.HexColor(INK), alignment=TA_LEFT)
S_TABLE_NUM = ParagraphStyle("tnum", parent=S_TABLE_B, alignment=TA_RIGHT)
S_TABLE_BOLD = ParagraphStyle("tbb", parent=S_TABLE_B, fontName="Helvetica-Bold")
S_TABLE_BOLD_NUM = ParagraphStyle("tbbn", parent=S_TABLE_NUM, fontName="Helvetica-Bold")


def make_table(rows, col_widths_cm, num_cols=None, last_row_bold=False):
    num_cols = set(num_cols or [])
    data = [[Paragraph(str(c), S_TABLE_H) for c in rows[0]]]
    for ridx, row in enumerate(rows[1:]):
        is_last = last_row_bold and ridx == len(rows) - 2
        line = []
        for j, c in enumerate(row):
            if is_last:
                style = S_TABLE_BOLD_NUM if j in num_cols else S_TABLE_BOLD
            else:
                style = S_TABLE_NUM if j in num_cols else S_TABLE_B
            line.append(Paragraph(str(c), style))
        data.append(line)

    cw = [w * cm for w in col_widths_cm]
    t = Table(data, colWidths=cw, repeatRows=1)

    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PRIMARY)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(SOFT_GRAY)),
        ("LINEBELOW", (0, 0), (-1, 0), 1.2, colors.HexColor(PRIMARY)),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor(LIGHT_BG)))
    if last_row_bold:
        cmds.append(("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#DDE6F0")))
        cmds.append(("LINEABOVE", (0, -1), (-1, -1), 1.0, colors.HexColor(PRIMARY)))
    t.setStyle(TableStyle(cmds))
    return t


# ================================================================
# Plan de tareas - kickoff 20 marzo 2026, defensa semana 25 mayo 2026
# ================================================================

INICIO_PROYECTO = datetime(2026, 3, 20)  # viernes - kickoff

# (nombre, fase, dias_offset_desde_inicio, duracion_dias_naturales)
TAREAS = [
    ("Análisis y diseño funcional",        "Análisis",     3,   7),  # L 23-mar -> D 29-mar
    ("Setup entorno + Docker + Postgres",  "Análisis",    10,   7),  # L 30-mar -> D 05-abr
    ("Pipeline de ingesta Cookidoo",       "Desarrollo",  17,  14),  # L 06-abr -> D 19-abr
    ("Normalización ingredientes + tests", "Desarrollo",  24,  14),  # L 13-abr -> D 26-abr
    ("Motor de matching SQL + Backend",    "Desarrollo",  38,  14),  # L 27-abr -> D 10-may
    ("Skill Alexa + Lambda + Cookidoo",    "Integración", 45,  14),  # L 04-may -> D 17-may
    ("Pruebas e iteración",                "Validación",  59,   7),  # L 18-may -> D 24-may
    ("Documentación TFG",                  "Cierre",       3,  63),  # transversal 23-mar -> 24-may
    ("Defensa y entrega",                  "Cierre",      66,   5),  # L 25-may -> V 29-may
]

FASE_COLOR = {
    "Análisis":    PRIMARY_LIGHT,
    "Desarrollo":  ACCENT,
    "Integración": PURPLE,
    "Validación":  GREEN,
    "Cierre":      GRAY,
}


# ================================================================
# Gráficos
# ================================================================

def chart_gantt(tmpdir):
    fig, ax = plt.subplots(figsize=(11, 5.6))
    n = len(TAREAS)

    for i, (nombre, fase, off, dur) in enumerate(TAREAS):
        y = n - 1 - i
        ini_d = INICIO_PROYECTO + timedelta(days=off)
        fin_d = ini_d + timedelta(days=dur)
        ax.barh(y, fin_d - ini_d, left=ini_d,
                color=FASE_COLOR[fase], edgecolor="white", linewidth=1.2,
                height=0.62)
        # Etiqueta de duración solo si hay sitio
        if dur >= 7:
            mid = ini_d + (fin_d - ini_d) / 2
            sem = max(1, round(dur / 7))
            ax.text(mid, y, f"{sem} sem.", ha="center", va="center",
                    color="white", fontsize=8.5, fontweight="bold")

    ax.set_yticks(range(n))
    ax.set_yticklabels([t[0] for t in reversed(TAREAS)])
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d-%b"))
    ax.tick_params(axis="x", rotation=30)
    ax.set_xlabel("Cronograma 2026")
    ax.set_title("Diagrama de Gantt — Plan de proyecto Thermovoz",
                 fontsize=13, pad=14, color=PRIMARY)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", linestyle=":", alpha=0.4)

    # Hito final: defensa semana del 25-may
    defensa = datetime(2026, 5, 25)
    ax.axvline(defensa, color=RED, linestyle="--", linewidth=1.2, alpha=0.7)
    ax.text(defensa, n - 0.2, "Defensa 25-may",
            color=RED, fontsize=8.5, rotation=90, va="top", ha="right",
            fontweight="bold")

    handles = [mpatches.Patch(color=c, label=f) for f, c in FASE_COLOR.items()]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.16),
              ncol=5, frameon=False, fontsize=9)

    fig.tight_layout()
    return save_chart(fig, "gantt", tmpdir)


def chart_costes(tmpdir):
    cats = ["Personal\n(desarrollo)", "Hardware\n(amortizado)",
            "Software\n(licencias)", "Cloud AWS\n(año 1)",
            "Cuotas RETA", "Marketing\ny dominio"]
    vals = [11400, 465, 240, 480, 960, 350]
    palette = [PRIMARY, GREEN, PURPLE, TEAL, ACCENT, RED]

    fig, ax = plt.subplots(figsize=(10, 4.8))
    y = np.arange(len(cats))
    ax.barh(y, vals, color=palette, edgecolor="white", height=0.62)
    ax.set_yticks(y)
    ax.set_yticklabels(cats)
    ax.invert_yaxis()
    ax.set_xlabel("Coste año 1 (€)")
    ax.set_title("Estructura de costes consolidada del año 1",
                 fontsize=13, pad=12, color=PRIMARY)
    for yi, v in zip(y, vals):
        ax.text(v + 200, yi, fmt_eur(v), va="center", fontsize=9.5, color=GRAY_DARK)
    ax.set_xlim(0, max(vals) * 1.22)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(
        lambda v, _: f"{v:,.0f}".replace(",", ".")))
    fig.tight_layout()
    return save_chart(fig, "costes", tmpdir)


# ================================================================
# Footer / portada
# ================================================================

def on_page(canv, doc):
    canv.saveState()
    canv.setStrokeColor(colors.HexColor(SOFT_GRAY))
    canv.setLineWidth(0.4)
    canv.line(MARGIN, 1.4 * cm, PAGE_W - MARGIN, 1.4 * cm)
    canv.setFont("Helvetica", 8.5)
    canv.setFillColor(colors.HexColor(GRAY))
    canv.drawString(MARGIN, 1.0 * cm,
                    "Thermovoz | Plan de intervención | Andrés Carrero Fraile")
    canv.drawRightString(PAGE_W - MARGIN, 1.0 * cm, f"Pág. {doc.page}")
    canv.restoreState()


def on_first_page(canv, doc):
    canv.saveState()
    canv.setFillColor(colors.HexColor(PRIMARY))
    canv.rect(0, PAGE_H - 6 * cm, PAGE_W, 6 * cm, fill=1, stroke=0)
    canv.setFillColor(colors.HexColor(ACCENT))
    canv.rect(0, PAGE_H - 6.4 * cm, PAGE_W, 0.4 * cm, fill=1, stroke=0)
    canv.restoreState()
    on_page(canv, doc)


# ================================================================
# Contenido
# ================================================================

def build_story(tmpdir: Path):
    s = []

    # ----- Portada -----
    s.append(Spacer(1, 1.6 * cm))
    s.append(Paragraph("Thermovoz", S_TITLE))
    s.append(Paragraph("Plan de intervención — Proyecto Intermodular", S_SUBTITLE))
    s.append(Spacer(1, 5.0 * cm))
    s.append(Paragraph("<b>Apartado 3 de la Guía del Proyecto Intermodular</b>", S_COVER_META))
    s.append(Paragraph("Autor: Andrés Carrero Fraile", S_COVER_META))
    s.append(Paragraph("Tutor/a: —", S_COVER_META))
    s.append(Paragraph(f"Fecha: {date.today().strftime('%d/%m/%Y')}", S_COVER_META))
    s.append(Spacer(1, 0.8 * cm))
    s.append(Paragraph(
        "<i>Documento que responde a los apartados 3, 3.1, 3.2 y 3.3 de la guía: "
        "obligaciones legales, ayudas y subvenciones, presupuesto desglosado y "
        "plan de proyecto con diagrama de Gantt para Thermovoz, asistente "
        "conversacional que conecta Alexa con la plataforma Cookidoo de Vorwerk.</i>",
        ParagraphStyle("ci", parent=S_BODY, fontSize=10,
                       textColor=colors.HexColor(GRAY_DARK), alignment=TA_LEFT)))
    s.append(PageBreak())

    # ============ 3. PLANIFICACIÓN ============
    s.append(Paragraph("3. Planificación de la intervención", S_H1))
    s.append(Paragraph(
        "La puesta en marcha de Thermovoz como negocio en España exige cumplir tres "
        "bloques de obligaciones: <b>fiscales</b> (Hacienda), <b>laborales</b> "
        "(Seguridad Social) y de <b>prevención de riesgos laborales</b>. Se asume el "
        "escenario de partida más realista: <b>autónomo (RETA)</b> sin trabajadores, "
        "con previsión de transformación a SLU si los ingresos del año 2 lo justifican.",
        S_BODY))
    s.append(GAP_M)

    obl_rows = [
        ["Bloque", "Obligación", "Periodicidad", "Coste / observación"],
        ["Fiscal", "Alta censal en actividad económica (modelo 036)",
         "Una vez", "Trámite gratuito; epígrafe IAE 763"],
        ["Fiscal", "Declaración de IVA (modelos 303 y 390)",
         "Trimestral + anual", "Tipo general 21%"],
        ["Fiscal", "Pago fraccionado de IRPF (modelo 130) y declaración anual (100)",
         "Trimestral + anual", "20% rendimiento neto en estim. directa"],
        ["Laboral", "Alta en RETA con tarifa plana de 80 €/mes",
         "Mensual (12 meses)", "≈ 960 €/año (vs ≈ 3.500 € sin tarifa plana)"],
        ["Laboral", "Cotización ordinaria por ingresos reales (a partir del año 2)",
         "Mensual", "≈ 230–310 €/mes según tramo"],
        ["PRL", "Coordinación de actividades empresariales (Art. 24 LPRL)",
         "Solo si se trabaja en sede de cliente", "Intercambio documental, sin coste"],
        ["PRL", "Servicio de Prevención Ajeno + reconocimiento médico anual",
         "Anual (solo si hay empleados)", "≈ 250–450 €/año"],
    ]
    s.append(make_table(obl_rows, [1.6, 6.4, 3.4, 4.6]))
    s.append(GAP_M)
    s.append(Paragraph(
        "Mientras la actividad se mantenga unipersonal, el grueso de la PRL se reduce "
        "a la coordinación del Art. 24 LPRL. El plan de prevención formal, la "
        "vigilancia de la salud y la formación obligatoria solo entran en juego "
        "cuando se incorpore el primer trabajador.",
        S_BODY))
    s.append(PageBreak())

    # ============ 3.1 AYUDAS ============
    s.append(Paragraph("3.1 Ayudas y subvenciones aplicables", S_H1))
    s.append(Paragraph(
        "Se han identificado cuatro instrumentos compatibles con el perfil del proyecto "
        "(autónomo, sector TIC, primer año). En conjunto reducen la necesidad de "
        "aportación propia en aproximadamente <b>8.500 €</b>.",
        S_BODY))
    s.append(GAP_M)

    ayu_rows = [
        ["Programa", "Organismo", "Tipo", "Importe orientativo"],
        ["Tarifa plana RETA",
         "Seguridad Social", "Reducción de cuota", "≈ 2.500 € (12 meses)"],
        ["Kit Digital — Segmento III",
         "Red.es / MINCOTUR", "Bono no reembolsable", "Hasta 6.000 €"],
        ["ENISA Jóvenes Emprendedores",
         "ENISA (estatal)", "Préstamo participativo", "25.000 — 75.000 €"],
        ["Cheque Innovación CCAA",
         "Junta autonómica", "Subvención puntual", "3.000 — 15.000 €"],
    ]
    s.append(make_table(ayu_rows, [4.0, 3.4, 4.0, 4.6]))
    s.append(GAP_M)
    s.append(Paragraph(
        "<b>Plan de captación</b>: Tarifa Plana y Kit Digital en el primer mes (no "
        "excluyentes); préstamo ENISA en el cuarto mes con las cuentas trimestrales.",
        S_BODY))

    # ============ 3.2 PRESUPUESTO ============
    s.append(Paragraph("3.2 Presupuesto", S_H1))

    # 3.2.1 Inversión y financiación
    s.append(Paragraph("3.2.1 Inversión inicial y plan de financiación", S_H2))
    s.append(Paragraph(
        "La inversión inicial cubre activos fijos (hardware y software) y el capital "
        "de trabajo de los tres primeros meses sin facturación.",
        S_BODY))
    s.append(GAP_S)

    inv_rows = [
        ["Concepto", "Importe", "Cubierto por"],
        ["Hardware (PC, monitor, periféricos, Echo Dot)",
         fmt_eur(1860), "Aportación propia"],
        ["Software y licencias anuales",
         fmt_eur(720), "Aportación propia"],
        ["Servicios cloud — provisión año 1",
         fmt_eur(480), "Kit Digital"],
        ["Marketing y dominios",
         fmt_eur(350), "Kit Digital"],
        ["Capital de trabajo (3 meses)",
         fmt_eur(5400), "ENISA + ahorro RETA"],
        ["TOTAL INVERSIÓN INICIAL", fmt_eur(8810), "—"],
    ]
    s.append(make_table(inv_rows, [8.0, 3.5, 4.5], num_cols=[1], last_row_bold=True))
    s.append(GAP_M)

    fin_rows = [
        ["Fuente de financiación", "Importe", "Coste financiero"],
        ["Aportación propia", fmt_eur(4000), "0%"],
        ["Tarifa plana RETA (ahorro vs cuota ordinaria)", fmt_eur(2500), "—"],
        ["Kit Digital — Segmento III", fmt_eur(6000), "0%"],
        ["Préstamo ENISA Jóvenes Emprendedores", fmt_eur(16310), "Eur. + 3,75%"],
        ["TOTAL FINANCIACIÓN", fmt_eur(28810), "—"],
    ]
    s.append(make_table(fin_rows, [8.0, 4.0, 4.0], num_cols=[1], last_row_bold=True))
    s.append(GAP_L)

    # 3.2.2 Hardware y software (compacto)
    s.append(Paragraph("3.2.2 Hardware y software a adquirir", S_H2))
    s.append(Paragraph(
        "El hardware se amortiza en 4 años y el software en 3 años.",
        S_BODY))
    s.append(GAP_S)

    hwsw_rows = [
        ["Concepto", "Detalle", "Importe"],
        ["PC de desarrollo", "Sobremesa Ryzen 7 / 32 GB / SSD 1 TB + monitor 27\" 1440p", fmt_eur(1320)],
        ["Periféricos y accesorios",
         "Teclado mecánico, ratón, auriculares, webcam y micro", fmt_eur(330)],
        ["Echo Dot 5ª gen.", "Dispositivo de pruebas Alexa", fmt_eur(60)],
        ["Backup y SAI", "Disco USB-C 2 TB + SAI 600 VA", fmt_eur(150)],
        ["Suite JetBrains All Products", "PyCharm, WebStorm, DataGrip (anual)", fmt_eur(289)],
        ["Ofimática y diseño",
         "Microsoft 365 + Adobe Acrobat Pro + Canva Pro (anual)", fmt_eur(389)],
        ["GitHub Pro", "Repos privados + Copilot (anual)", fmt_eur(42)],
        ["TOTAL", "", fmt_eur(2580)],
    ]
    s.append(make_table(hwsw_rows, [4.4, 7.6, 4.0], num_cols=[2], last_row_bold=True))
    s.append(GAP_L)

    # 3.2.3 Costes desarrollo (compactado en bloques)
    s.append(Paragraph("3.2.3 Costes derivados del desarrollo", S_H2))
    s.append(Paragraph(
        "El desarrollo consume <b>380 horas-persona</b>, valoradas a 30 €/h (tarifa "
        "de mercado para perfil junior, ver 3.2.4). Es el coste dominante del año 1.",
        S_BODY))
    s.append(GAP_S)

    dev_rows = [
        ["Bloque", "Horas", "Coste"],
        ["Análisis, diseño y entorno (incluye Docker + Postgres)", "50", fmt_eur(1500)],
        ["Ingesta Cookidoo + normalización de ingredientes + tests", "100", fmt_eur(3000)],
        ["Motor de matching SQL + Backend FastAPI", "75", fmt_eur(2250)],
        ["Skill Alexa + Lambda + integración escritura Cookidoo", "75", fmt_eur(2250)],
        ["Pruebas, iteración y documentación", "80", fmt_eur(2400)],
        ["TOTAL DESARROLLO", "380", fmt_eur(11400)],
    ]
    s.append(make_table(dev_rows, [10.0, 2.5, 3.5], num_cols=[1, 2], last_row_bold=True))
    s.append(GAP_L)

    # 3.2.4 Personal
    s.append(Paragraph("3.2.4 Costes de personal — €/hora", S_H2))
    s.append(Paragraph(
        "La tarifa horaria interna se calcula a partir del coste laboral total anual "
        "dividido entre las horas productivas reales. La tarifa de venta a cliente "
        "aplica un multiplicador 2,2–2,5× para cubrir gastos generales, tiempos no "
        "facturables y margen.",
        S_BODY))
    s.append(GAP_S)

    pers_rows = [
        ["Perfil", "Bruto anual", "Coste empresa", "Horas prod./año", "Tarifa interna €/h"],
        ["Junior (autónomo, autoempleo)",
         fmt_eur(18000), fmt_eur(21000), "1.700", "12,35"],
        ["Junior (cuenta ajena, conv. TIC)",
         fmt_eur(17500), fmt_eur(23100), "1.700", "13,59"],
        ["Mid / freelance",
         fmt_eur(35000), fmt_eur(42000), "1.600", "26,25"],
        ["Senior / consultor",
         fmt_eur(55000), fmt_eur(66000), "1.500", "44,00"],
    ]
    s.append(make_table(pers_rows, [4.6, 2.6, 2.6, 3.0, 3.2], num_cols=[1, 2, 3, 4]))
    s.append(GAP_S)
    s.append(Paragraph(
        "Para Thermovoz se imputa la tarifa <b>30 €/h</b> de venta (×2,4 sobre coste "
        "junior autoempleado), aplicada en el apartado 3.2.3.",
        S_BODY))

    # 3.2.5 Fidelización
    s.append(Paragraph("3.2.5 Conveniencia de fidelizar al cliente", S_H2))
    s.append(Paragraph(
        "Diversos estudios (Bain &amp; Co., HubSpot 2024) cifran que captar un cliente "
        "nuevo cuesta 5–7 veces más que retener uno existente. En una skill freemium "
        "con churn mensual del 10%, la fidelización es el determinante principal "
        "de la rentabilidad.",
        S_BODY))
    s.append(GAP_S)

    fid_rows = [
        ["Acción", "Coste anual", "Impacto esperado"],
        ["Newsletter mensual con recetas nuevas", fmt_eur(180),
         "Reduce el churn ≈ 2 p.p."],
        ["Programa de referidos (mes gratis por amigo)", fmt_eur(420),
         "Captación orgánica adicional"],
        ["Recetas exclusivas para suscriptores Premium", fmt_eur(360),
         "Justifica el precio del plan"],
        ["Soporte por correo &lt; 24 h y descuento anual del 20%", fmt_eur(0),
         "Eleva NPS y favorece el cobro anticipado"],
        ["TOTAL", fmt_eur(960), ""],
    ]
    s.append(make_table(fid_rows, [7.0, 2.6, 6.4], num_cols=[1], last_row_bold=True))
    s.append(GAP_S)
    s.append(Paragraph(
        "Con un ARPU anual neto de 14 €/usuario, reducir el churn del 10% al 7% "
        "alarga la vida media del cliente de 10 a 14 meses; el ROI es positivo "
        "a partir de 200 suscriptores activos.",
        S_BODY))

    # 3.2.6 Amortización
    s.append(Paragraph("3.2.6 Amortización de gastos a varios proyectos", S_H2))
    s.append(Paragraph(
        "Los activos fijos se amortizan según las tablas oficiales de la AEAT. "
        "Con una cartera de tres proyectos activos, el gasto se reparte "
        "proporcionalmente al uso.",
        S_BODY))
    s.append(GAP_S)

    amort_rows = [
        ["Activo", "Importe", "Vida útil", "Amort. anual", "Imputado a Thermovoz"],
        ["Equipo informático",
         fmt_eur(1860), "4 años (25%)", fmt_eur(465), fmt_eur(155)],
        ["Software de productividad",
         fmt_eur(720), "3 años (33%)", fmt_eur(240), fmt_eur(80)],
        ["TOTAL año 1", fmt_eur(2580), "—", fmt_eur(705), fmt_eur(235)],
    ]
    s.append(make_table(amort_rows, [4.4, 2.4, 2.6, 2.8, 3.8],
                        num_cols=[1, 3, 4], last_row_bold=True))
    s.append(PageBreak())  # 3.3 a su pagina propia con el Gantt

    # ============ 3.3 PLAN DE PROYECTO ============
    s.append(Paragraph("3.3 Plan de proyecto — diagrama de Gantt", S_H1))
    s.append(Paragraph(
        "El plan se organiza en <b>9 tareas</b> agrupadas en 5 fases (Análisis, "
        "Desarrollo, Integración, Validación y Cierre). Kickoff el viernes <b>20 de "
        "marzo de 2026</b> y entrega/defensa la semana del <b>25 de mayo de 2026</b>: "
        "10 semanas naturales, 9 efectivas de trabajo.",
        S_BODY))
    s.append(GAP_M)

    tareas_rows = [["#", "Tarea", "Fase", "Inicio", "Fin"]]
    for i, (nombre, fase, off, dur) in enumerate(TAREAS, 1):
        ini_d = INICIO_PROYECTO + timedelta(days=off)
        fin_d = ini_d + timedelta(days=dur)
        tareas_rows.append([
            f"T{i}", nombre, fase,
            ini_d.strftime("%d-%m-%Y"),
            fin_d.strftime("%d-%m-%Y"),
        ])
    s.append(make_table(tareas_rows, [1.2, 6.6, 2.4, 2.9, 2.9]))
    s.append(GAP_M)
    s.append(chart_flowable(chart_gantt(tmpdir)))
    s.append(Paragraph(
        "Figura 2. Diagrama de Gantt. La línea roja vertical marca el hito de "
        "entrega/defensa. La tarea «Documentación TFG» es transversal a todo el "
        "desarrollo.",
        S_CAPTION))

    return s


# ================================================================
# Main
# ================================================================

def main():
    print("Generando PDF Plan de intervencion - Thermovoz...")
    with tempfile.TemporaryDirectory() as td:
        story = build_story(Path(td))
        doc = SimpleDocTemplate(
            str(OUTPUT),
            pagesize=A4,
            leftMargin=MARGIN, rightMargin=MARGIN,
            topMargin=MARGIN, bottomMargin=MARGIN + 0.6 * cm,
            title="Thermovoz - Plan de intervencion",
            author="Andres Carrero Fraile",
        )
        doc.build(story, onFirstPage=on_first_page, onLaterPages=on_page)

    size_kb = OUTPUT.stat().st_size / 1024
    print(f"OK: {OUTPUT}  ({size_kb:.0f} KB)")
    try:
        from pypdf import PdfReader
        n = len(PdfReader(str(OUTPUT)).pages)
        print(f"    {n} paginas")
    except ImportError:
        pass


if __name__ == "__main__":
    main()
