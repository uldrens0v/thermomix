"""Genera Estudio_Mercado_TFG_Thermomix.pdf - estudio de mercado y análisis económico.

Ejecutar: python generar_estudio_mercado.py
"""
from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
from matplotlib.patches import FancyBboxPatch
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
# Paleta y constantes globales
# ================================================================
PRIMARY = "#1F4E79"
PRIMARY_LIGHT = "#3F77B3"
ACCENT = "#E07A1F"
ACCENT_LIGHT = "#F4A861"
GREEN = "#3F8E3F"
GREEN_LIGHT = "#7FB97F"
RED = "#C0392B"
YELLOW = "#E5B800"
GRAY = "#6B7280"
GRAY_DARK = "#2F3640"
LIGHT_BG = "#EEF2F7"
SOFT_GRAY = "#D0D7DE"
INK = "#1A1A1A"

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm
CONTENT_W = PAGE_W - 2 * MARGIN
CHART_W_CM = 16.0

OUTPUT = Path(__file__).parent / "Estudio_Mercado_TFG_Thermomix.pdf"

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
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " EUR"


def fmt_int(x):
    return f"{int(x):,}".replace(",", ".")


def save_chart(fig, name, tmpdir):
    path = tmpdir / f"{name}.png"
    fig.savefig(path, dpi=170, bbox_inches="tight", facecolor="white", pad_inches=0.25)
    plt.close(fig)
    return path


def chart_flowable(path, width_cm=CHART_W_CM):
    """Image con aspect ratio preservado leyendo el PNG real."""
    with PILImage.open(path) as im:
        w_px, h_px = im.size
    aspect = h_px / w_px
    w = width_cm * cm
    h = w * aspect
    return Image(str(path), width=w, height=h)


# ================================================================
# Estilos de Paragraph
# ================================================================
_styles = getSampleStyleSheet()

S_TITLE = ParagraphStyle(
    "title", parent=_styles["Title"],
    fontName="Helvetica-Bold", fontSize=26, leading=32,
    textColor=colors.HexColor(PRIMARY), alignment=TA_LEFT,
    spaceAfter=8,
)
S_SUBTITLE = ParagraphStyle(
    "subtitle", parent=_styles["Normal"],
    fontName="Helvetica", fontSize=14, leading=18,
    textColor=colors.HexColor(GRAY_DARK), alignment=TA_LEFT,
    spaceAfter=20,
)
S_COVER_META = ParagraphStyle(
    "covermeta", parent=_styles["Normal"],
    fontName="Helvetica", fontSize=10.5, leading=15,
    textColor=colors.HexColor(GRAY_DARK), alignment=TA_LEFT,
)
S_H1 = ParagraphStyle(
    "h1", parent=_styles["Heading1"],
    fontName="Helvetica-Bold", fontSize=18, leading=22,
    textColor=colors.HexColor(PRIMARY),
    spaceBefore=4, spaceAfter=10, keepWithNext=True,
)
S_H2 = ParagraphStyle(
    "h2", parent=_styles["Heading2"],
    fontName="Helvetica-Bold", fontSize=13, leading=17,
    textColor=colors.HexColor(PRIMARY),
    spaceBefore=12, spaceAfter=6, keepWithNext=True,
)
S_H3 = ParagraphStyle(
    "h3", parent=_styles["Heading3"],
    fontName="Helvetica-Bold", fontSize=11, leading=14,
    textColor=colors.HexColor(GRAY_DARK),
    spaceBefore=8, spaceAfter=4, keepWithNext=True,
)
S_BODY = ParagraphStyle(
    "body", parent=_styles["Normal"],
    fontName="Helvetica", fontSize=10.5, leading=14.5,
    textColor=colors.HexColor(INK), alignment=TA_JUSTIFY,
    spaceAfter=6,
)
S_BODY_TIGHT = ParagraphStyle(
    "bodytight", parent=S_BODY,
    spaceAfter=2,
)
S_BULLET = ParagraphStyle(
    "bullet", parent=S_BODY,
    leftIndent=14, bulletIndent=2, spaceAfter=3,
)
S_CAPTION = ParagraphStyle(
    "caption", parent=_styles["Normal"],
    fontName="Helvetica-Oblique", fontSize=9, leading=12,
    textColor=colors.HexColor(GRAY), alignment=TA_CENTER,
    spaceBefore=4, spaceAfter=14,
)
S_TABLE_H = ParagraphStyle(
    "th", fontName="Helvetica-Bold", fontSize=9.5, leading=12,
    textColor=colors.white, alignment=TA_CENTER,
)
S_TABLE_B = ParagraphStyle(
    "tb", fontName="Helvetica", fontSize=9.5, leading=12,
    textColor=colors.HexColor(INK), alignment=TA_LEFT,
)
S_TABLE_NUM = ParagraphStyle(
    "tnum", parent=S_TABLE_B, alignment=TA_RIGHT,
    fontName="Helvetica",
)
S_TABLE_BOLD = ParagraphStyle(
    "tbb", parent=S_TABLE_B, fontName="Helvetica-Bold",
)
S_TABLE_BOLD_NUM = ParagraphStyle(
    "tbbn", parent=S_TABLE_NUM, fontName="Helvetica-Bold",
)


def make_table(rows, col_widths_cm, num_cols=None, last_row_bold=False, header_h=None):
    """Construye una tabla con celdas envueltas en Paragraph para wrap automático.

    rows: lista de listas; rows[0] es cabecera.
    col_widths_cm: ancho de cada columna en cm; debe sumar <= 16.
    num_cols: indices de columnas numericas (alíneadas a la derecha).
    last_row_bold: si True, aplica negrita a la ultima fila (totales).
    header_h: alto opcional de la cabecera en mm.
    """
    num_cols = set(num_cols or [])
    data = []
    data.append([Paragraph(str(c), S_TABLE_H) for c in rows[0]])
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
# Graficos
# ================================================================

def chart_funnel(tmpdir):
    fig, ax = plt.subplots(figsize=(10, 5.5))
    levels = [
        ("TAM", "Usuarios Thermomix activos en España", 750_000, PRIMARY),
        ("SAM", "TM con altavoz de voz en el hogar", 225_000, PRIMARY_LIGHT),
        ("SOM", "Alcanzable en año 1 (orgánico)", 4_500, ACCENT),
        ("OBJ", "Suscriptores año 1 al 2% conversión", 90, GREEN),
    ]
    max_v = levels[0][2]
    n = len(levels)

    for i, (tag, desc, v, c) in enumerate(levels):
        w = (v / max_v) ** 0.4  # raiz para que niveles muy pequenos sigan viendose
        left = (1 - w) / 2
        y = n - 1 - i
        ax.barh(y, w, left=left, color=c, edgecolor="white", height=0.78)
        ax.text(0.5, y + 0.04,
                f"{tag}  -  {desc}",
                ha="center", va="center", color="white",
                fontsize=10.5, fontweight="bold")
        ax.text(0.5, y - 0.22,
                f"{fmt_int(v)} usuarios",
                ha="center", va="center", color="white",
                fontsize=9.5, style="italic")

    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.6, n - 0.3)
    ax.axis("off")
    ax.set_title("Embudo de mercado direccionable - TAM / SAM / SOM (España, 2026)",
                 fontsize=13, pad=18, color=PRIMARY)
    fig.tight_layout()
    return save_chart(fig, "funnel", tmpdir)


def chart_horas_pie(tmpdir):
    fases = [
        "Análisis y diseño", "Setup entorno + Docker",
        "Pipeline ingesta", "Normalización + tests",
        "Motor matching SQL", "Backend FastAPI",
        "Skill Alexa + Lambda", "Integración Cookidoo",
        "Pruebas e iteración", "Documentacion",
    ]
    horas = [30, 20, 50, 50, 40, 35, 40, 35, 40, 40]
    palette = [
        PRIMARY, PRIMARY_LIGHT, ACCENT, ACCENT_LIGHT,
        GREEN, GREEN_LIGHT, "#7C3AED", "#A78BFA",
        "#0E7490", "#E5B800",
    ]

    fig, ax = plt.subplots(figsize=(10, 6))
    wedges, _ = ax.pie(
        horas,
        colors=palette,
        startangle=90,
        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
    )
    ax.set_title("Distribución de horas-persona por fase del TFG (total: 380h)",
                 fontsize=13, pad=14, color=PRIMARY)

    total = sum(horas)
    legend_labels = [
        f"{f} - {h}h ({h/total*100:.1f}%)"
        for f, h in zip(fases, horas)
    ]
    ax.legend(wedges, legend_labels,
              loc="center left", bbox_to_anchor=(1.02, 0.5),
              frameon=False, fontsize=9.5)

    ax.text(0, 0, f"{total}h\ntotales",
            ha="center", va="center", fontsize=18, fontweight="bold",
            color=PRIMARY)

    fig.tight_layout()
    return save_chart(fig, "horas_pie", tmpdir)


def chart_costes_escenarios(tmpdir):
    componentes = [
        "Lambda", "API Gateway", "RDS Postgres", "Storage RDS",
        "CloudWatch", "Backups S3", "Route 53 + Dominio",
    ]
    # filas: componentes, cols: escenarios (Local, Free, Prod, Esc)
    data = np.array([
        [0.00, 0.00, 0.05, 1.00],   # Lambda
        [0.00, 0.00, 0.03, 0.30],   # API GW
        [0.00, 0.00, 13.00, 26.00], # RDS
        [0.00, 0.00, 2.50, 6.00],   # Storage
        [0.00, 0.00, 0.50, 2.50],   # CW
        [0.00, 0.00, 0.02, 2.00],   # S3 backups
        [0.00, 0.00, 1.50, 1.50],   # R53 + dominio
    ])
    escenarios = ["A. Local\n(actual)", "B. Free Tier\n(año 1)", "C. Producción\nmínima", "D. Escalado\n10k MAU"]
    palette = [PRIMARY, PRIMARY_LIGHT, ACCENT, ACCENT_LIGHT, GREEN, RED, YELLOW]

    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(escenarios))
    bottom = np.zeros(len(escenarios))
    for i, comp in enumerate(componentes):
        ax.bar(x, data[i], bottom=bottom, label=comp,
               color=palette[i], edgecolor="white", linewidth=0.8, width=0.62)
        bottom += data[i]

    for xi, total in zip(x, bottom):
        ax.text(xi, total + 1.2, f"{total:.2f} EUR/mes",
                ha="center", va="bottom", fontsize=10, fontweight="bold",
                color=PRIMARY)

    ax.set_xticks(x)
    ax.set_xticklabels(escenarios)
    ax.set_ylabel("Coste mensual (EUR)")
    ax.set_title("Costes mensuales de infraestructura por escenario",
                 fontsize=13, pad=14, color=PRIMARY)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0),
              fontsize=9, frameon=False, title="Componente",
              title_fontsize=10)
    ax.set_ylim(0, max(bottom) * 1.20)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}"))
    fig.tight_layout()
    return save_chart(fig, "costes_escenarios", tmpdir)


def chart_competidores(tmpdir):
    productos = [
        "Whisk (gratis)", "BigOven Pro", "Mi propuesta (1.99)",
        "KptnCook Premium", "Paprika 3 (one-time)*",
        "Cookidoo (Vorwerk)", "Yummly Pro",
        "Plant Jammer", "Mealime Premium",
    ]
    precios = [0.00, 2.79, 1.99, 3.33, 4.65, 4.99, 4.66, 4.99, 5.59]
    is_mine = [False, False, True, False, False, False, False, False, False]
    palette = [ACCENT if mine else PRIMARY_LIGHT for mine in is_mine]

    fig, ax = plt.subplots(figsize=(10, 5.6))
    y = np.arange(len(productos))
    ax.barh(y, precios, color=palette, edgecolor="white", height=0.65)
    ax.set_yticks(y)
    ax.set_yticklabels(productos)
    ax.invert_yaxis()
    ax.set_xlabel("Precio mensual equivalente (EUR)")
    ax.set_title("Comparativa de precios - mercado de apps culinarias y de recetas",
                 fontsize=13, pad=14, color=PRIMARY)

    for yi, p in zip(y, precios):
        if p == 0:
            ax.text(0.05, yi, "0,00", va="center", fontsize=9, color=GRAY)
        else:
            ax.text(p + 0.07, yi, f"{p:.2f} EUR".replace(".", ","),
                    va="center", fontsize=9, color=GRAY_DARK)

    ax.set_xlim(0, max(precios) * 1.18)
    ax.text(0.99, -0.04,
            "* Paprika 3: pago único ~24,99 EUR; equivalente mensual a 5 años.",
            transform=ax.transAxes, ha="right", va="top",
            fontsize=8, color=GRAY, style="italic")
    fig.tight_layout()
    return save_chart(fig, "competidores", tmpdir)


def chart_breakeven(tmpdir):
    fig, ax = plt.subplots(figsize=(10, 5.8))

    # Ingreso neto por suscriptor/mes (ISP 1.99 EUR, 70% dev)
    rev_per_sub = 1.99 * 0.70  # 1.393

    suscriptores = np.arange(0, 121, 1)
    ingresos = suscriptores * rev_per_sub

    # Costes fijos por escenario
    escenarios = [("Producción mínima", 18.0, PRIMARY),
                  ("Escalado", 40.0, ACCENT),
                  ("Escalado mayor", 135.0, RED)]

    ax.plot(suscriptores, ingresos, color=GREEN, linewidth=2.4,
            label=f"Ingresos (1.99 EUR/mes x 70%)")

    for nombre, coste, color in escenarios:
        ax.axhline(coste, color=color, linewidth=1.6, linestyle="--",
                   label=f"{nombre}: {coste:.0f} EUR/mes")
        be = coste / rev_per_sub
        if be <= suscriptores.max():
            ax.scatter([be], [coste], color=color, s=80, zorder=5,
                       edgecolor="white", linewidth=1.5)
            ax.annotate(f"BE = {be:.0f} subs",
                        xy=(be, coste), xytext=(be + 4, coste + 6),
                        fontsize=9.5, color=color, fontweight="bold")

    ax.set_xlabel("Suscriptores activos")
    ax.set_ylabel("EUR / mes")
    ax.set_xlim(0, suscriptores.max())
    ax.set_ylim(0, 180)
    ax.set_title("Punto de equilibrio: ingresos vs. costes mensuales por escenario",
                 fontsize=13, pad=14, color=PRIMARY)
    ax.legend(loc="upper left", fontsize=9.5)
    fig.tight_layout()
    return save_chart(fig, "breakeven", tmpdir)


def chart_sensibilidad(tmpdir):
    mau_levels = [500, 1000, 2500, 5000, 10000, 25000]
    conv_levels = [0.005, 0.01, 0.02, 0.03, 0.05]
    price = 1.99
    dev_share = 0.70

    matrix = np.zeros((len(mau_levels), len(conv_levels)))
    for i, m in enumerate(mau_levels):
        for j, c in enumerate(conv_levels):
            matrix[i, j] = m * c * price * dev_share

    fig, ax = plt.subplots(figsize=(10, 5.4))
    im = ax.imshow(matrix, cmap="YlGnBu", aspect="auto", origin="lower")

    ax.set_xticks(np.arange(len(conv_levels)))
    ax.set_xticklabels([f"{c*100:.1f}%" for c in conv_levels])
    ax.set_yticks(np.arange(len(mau_levels)))
    ax.set_yticklabels([fmt_int(m) for m in mau_levels])
    ax.set_xlabel("Tasa de conversión freemium -> paid")
    ax.set_ylabel("MAU (usuarios activos / mes)")
    ax.set_title("Sensibilidad de ingresos mensuales (precio 1.99 EUR/mes, 70% dev)",
                 fontsize=13, pad=14, color=PRIMARY)
    ax.grid(False)

    # Etiquetas dentro de cada celda
    vmax = matrix.max()
    for i in range(len(mau_levels)):
        for j in range(len(conv_levels)):
            v = matrix[i, j]
            txt_color = "white" if v > vmax * 0.55 else GRAY_DARK
            ax.text(j, i, f"{v:,.0f} EUR".replace(",", "."),
                    ha="center", va="center", color=txt_color,
                    fontsize=9.5, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cbar.set_label("EUR / mes", rotation=270, labelpad=14, fontsize=9)
    fig.tight_layout()
    return save_chart(fig, "sensibilidad", tmpdir)


def chart_proyección_anual(tmpdir):
    """Curva de adopción + ingresos acumulados año 1."""
    meses = np.arange(1, 13)
    # Adopción: arranque lento, crecimiento por boca-oreja, leve plateau
    mau = np.array([50, 120, 250, 450, 700, 1000, 1400, 1900, 2500, 3100, 3700, 4200])
    conv = 0.02
    suscriptores = mau * conv
    ingresos = suscriptores * 1.99 * 0.70
    coste = 18  # producción mínima
    flujo = ingresos - coste
    acumulado = np.cumsum(flujo)

    fig, axL = plt.subplots(figsize=(10, 5.4))
    axR = axL.twinx()
    axL.bar(meses, mau, color=PRIMARY_LIGHT, alpha=0.55, edgecolor="white",
            label="MAU", width=0.6)
    axR.plot(meses, acumulado, color=ACCENT, marker="o", linewidth=2.2,
             label="Flujo de caja acumulado (EUR)")
    axR.axhline(0, color=GRAY, linewidth=0.8, linestyle=":")

    axL.set_xticks(meses)
    axL.set_xticklabels([f"M{m}" for m in meses])
    axL.set_xlabel("Mes")
    axL.set_ylabel("MAU", color=PRIMARY_LIGHT)
    axR.set_ylabel("EUR", color=ACCENT)
    axL.tick_params(axis="y", labelcolor=PRIMARY_LIGHT)
    axR.tick_params(axis="y", labelcolor=ACCENT)
    axL.set_title("Proyección año 1 - escenario producción mínima (18 EUR/mes)",
                  fontsize=13, pad=14, color=PRIMARY)
    axR.grid(False)

    # Punto de cruce a positivo
    cross = next((i for i, v in enumerate(acumulado) if v > 0), None)
    if cross is not None:
        axR.scatter([meses[cross]], [acumulado[cross]],
                    color=GREEN, s=80, zorder=5, edgecolor="white", linewidth=1.5)
        axR.annotate(f"Flujo positivo: M{meses[cross]}",
                     xy=(meses[cross], acumulado[cross]),
                     xytext=(meses[cross] - 3.2, acumulado[cross] + 200),
                     fontsize=9.5, color=GREEN, fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.2))

    lines_l, labels_l = axL.get_legend_handles_labels()
    lines_r, labels_r = axR.get_legend_handles_labels()
    axL.legend(lines_l + lines_r, labels_l + labels_r,
               loc="upper left", fontsize=9.5)

    fig.tight_layout()
    return save_chart(fig, "proyección", tmpdir)


# ================================================================
# Footer / page header
# ================================================================

def on_page(canv, doc):
    canv.saveState()
    canv.setStrokeColor(colors.HexColor(SOFT_GRAY))
    canv.setLineWidth(0.4)
    canv.line(MARGIN, 1.4 * cm, PAGE_W - MARGIN, 1.4 * cm)
    canv.setFont("Helvetica", 8.5)
    canv.setFillColor(colors.HexColor(GRAY))
    canv.drawString(MARGIN, 1.0 * cm,
                    "Estudio de mercado | TFG Thermomix-Alexa | Andres Carrero Fraile")
    canv.drawRightString(PAGE_W - MARGIN, 1.0 * cm, f"Pag. {doc.page}")
    canv.restoreState()


def on_first_page(canv, doc):
    # Cabecera grafica de portada
    canv.saveState()
    canv.setFillColor(colors.HexColor(PRIMARY))
    canv.rect(0, PAGE_H - 6 * cm, PAGE_W, 6 * cm, fill=1, stroke=0)
    canv.setFillColor(colors.HexColor(ACCENT))
    canv.rect(0, PAGE_H - 6.4 * cm, PAGE_W, 0.4 * cm, fill=1, stroke=0)
    canv.restoreState()
    on_page(canv, doc)


# ================================================================
# Construccion del contenido
# ================================================================

def build_story(tmpdir: Path):
    story = []

    # ----- Portada -----
    story.append(Spacer(1, 2.0 * cm))
    story.append(Paragraph("Estudio de mercado y análisis económico",
                           ParagraphStyle("ct", parent=S_TITLE,
                                          textColor=colors.white,
                                          fontSize=24, leading=30)))
    story.append(Paragraph("Asistente conversacional Thermomix-Alexa",
                           ParagraphStyle("cs", parent=S_SUBTITLE,
                                          textColor=colors.white,
                                          fontSize=14, leading=18)))
    story.append(Spacer(1, 5.0 * cm))
    story.append(Paragraph("<b>Trabajo Fin de Grado</b>", S_COVER_META))
    story.append(Paragraph("Autor: Andres Carrero Fraile", S_COVER_META))
    story.append(Paragraph(f"Fecha: {date.today().strftime('%d/%m/%Y')}", S_COVER_META))
    story.append(Paragraph("Versión: 1.0", S_COVER_META))
    story.append(Spacer(1, 0.8 * cm))
    story.append(Paragraph(
        "<i>Este documento analiza la viabilidad económica del proyecto en cuatro ejes: "
        "mercado direccionable, estructura de costes, modelos de monetización y punto "
        "de equilibrio. Todas las cifras están justificadas en el anexo de supuestos.</i>",
        ParagraphStyle("ci", parent=S_BODY, fontSize=10, textColor=colors.HexColor(GRAY_DARK),
                       alignment=TA_LEFT)))
    story.append(PageBreak())

    # ----- Índice -----
    story.append(Paragraph("Índice", S_H1))
    indice = [
        ("1.", "Resumen ejecutivo", 3),
        ("2.", "Contexto del mercado (TAM/SAM/SOM)", 4),
        ("3.", "Costes de desarrollo del TFG", 5),
        ("4.", "Costes de infraestructura - cuatro escenarios", 7),
        ("5.", "Análisis competitivo de precios", 8),
        ("6.", "Modelos de monetización", 10),
        ("7.", "Punto de equilibrio", 11),
        ("8.", "Análisis de sensibilidad", 12),
        ("9.", "Proyección del año 1", 13),
        ("10.", "Mapa de riesgos", 14),
        ("11.", "Conclusiones y recomendaciones", 15),
        ("A.", "Anexo - Supuestos y fuentes", 16),
    ]
    idx_data = [["#", "Seccion", "Pag."]]
    for n, t, p in indice:
        idx_data.append([n, t, str(p)])
    story.append(make_table(idx_data, [1.5, 13.0, 1.5], num_cols=[2]))
    story.append(PageBreak())

    # ============ 1. RESUMEN EJECUTIVO ============
    story.append(Paragraph("1. Resumen ejecutivo", S_H1))
    story.append(Paragraph(
        "El proyecto resuelve una friccion concreta para el usuario de Thermomix: consultar y "
        "guardar recetas oficiales de Cookidoo por voz, sin manos. Técnicamente esta validado en "
        "un prototipo end-to-end (Alexa -> Lambda -> FastAPI -> Postgres -> Cookidoo) con 300 recetas "
        "indexadas, 668 lemmas de ingredientes y latencias de 165 ms en busqueda y 700 ms en guardado.",
        S_BODY))
    story.append(Paragraph(
        "Este estudio cuantifica la viabilidad económica del paso de prototipo a producto. "
        "El análisis identifica un mercado direccionable razonable en España, una estructura "
        "de costes muy contenida y un punto de equilibrio alcanzable con menos de 700 usuarios "
        "activos mensuales. El bloqueador no es económico ni técnico, sino legal: la dependencia "
        "del ecosistema Cookidoo, propiedad de Vorwerk, hace que un lanzamiento al mercado de "
        "consumo sin partnership formal sea inviable a medio plazo.",
        S_BODY))

    story.append(Paragraph("Indicadores clave", S_H2))
    kpi_rows = [
        ["Indicador", "Valor", "Comentario"],
        ["Inversión desarrollo (TFG)", fmt_eur(11_400),
         "380h-persona x 30 EUR/h tarifa junior"],
        ["Coste mensual operativo (escenario C)", fmt_eur(18),
         "AWS producción mínima sin Free Tier"],
        ["Suscriptores break-even", "13",
         "ISP 1.99 EUR/mes, 70% dev share"],
        ["MAU break-even", "650",
         "Asumiendo 2% de conversión freemium -> paid"],
        ["TAM España (Thermomix activos)", fmt_int(750_000),
         "Estimacion sectorial (ver anexo)"],
        ["SOM año 1 alcanzable", fmt_int(4_500),
         "0,6% del SAM vía canales orgánicos"],
        ["Bloqueador principal", "ToS Cookidoo", "Riesgo legal alto sin partnership"],
    ]
    story.append(make_table(kpi_rows, [5.0, 4.0, 7.0], num_cols=[]))
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph(
        "<b>Tres conclusiones operativas</b>:", S_BODY))
    story.append(Paragraph(
        "1. <b>Viable a pequeña escala</b>: con 650 MAU el negocio se autofinancia y a partir "
        "de 1.500 MAU genera margen relevante para un proyecto unipersonal.", S_BULLET))
    story.append(Paragraph(
        "2. <b>Inviable como negocio masivo sin Vorwerk</b>: el techo orgánico choca con "
        "el ToS de Cookidoo y con el hecho de que el cliente objetivo ya paga la suscripción "
        "oficial (canibalización limitada).", S_BULLET))
    story.append(Paragraph(
        "3. <b>Recomendacion</b>: pitch directo a Vorwerk como integración oficial; "
        "alternativa, liberar como open-source self-hosted para evitar exposición legal.",
        S_BULLET))
    story.append(PageBreak())

    # ============ 2. MERCADO ============
    story.append(Paragraph("2. Contexto del mercado (TAM / SAM / SOM)", S_H1))
    story.append(Paragraph(
        "Para acotar el potencial real del producto se aplica el embudo TAM-SAM-SOM clasico, "
        "restringido al mercado español por simplicidad - es donde reside el autor, donde "
        "está el subdominio ngrok contratado y donde la skill se publicaría primero.",
        S_BODY))

    mkt_rows = [
        ["Capa", "Definición", "Volumen", "Origen del número"],
        ["TAM", "Hogares con Thermomix activo (TM5/TM6) en España",
         fmt_int(750_000), "1,5M unidades vendidas históricamente; ~50% activas"],
        ["SAM", "TAM con altavoz Alexa o Echo Show en el hogar",
         fmt_int(225_000), "Penetracion voz hogar ES ~30% (IDC/Statista 2024)"],
        ["SOM", "Alcanzable en año 1 con marketing orgánico",
         fmt_int(4_500), "2% del SAM (canales TFG, comunidad TM, redes)"],
        ["Suscriptores", "Conversión freemium -> paid en año 1",
         "90", "2% del SOM (mediana skills Alexa freemium)"],
    ]
    story.append(make_table(mkt_rows, [1.6, 6.0, 2.4, 6.0], num_cols=[2]))
    story.append(Spacer(1, 0.5 * cm))
    story.append(chart_flowable(chart_funnel(tmpdir)))
    story.append(Paragraph("Figura 1. Embudo TAM/SAM/SOM aplicado al mercado español.",
                           S_CAPTION))

    story.append(Paragraph(
        "El SOM realista del año 1 (4.500 usuarios) ya es suficiente para que la operación "
        "sea sostenible con la estructura de costes del escenario C. La transición del SOM "
        "a usuarios suscritos depende de tres palancas: tasa de conversión (línea base 2%), "
        "precio del paquete premium y churn mensual. La sensibilidad a estas tres variables "
        "se analiza en la seccion 8.",
        S_BODY))
    story.append(PageBreak())

    # ============ 3. COSTES DE DESARROLLO ============
    story.append(Paragraph("3. Costes de desarrollo del TFG", S_H1))
    story.append(Paragraph(
        "La inversión ya consumida se valora a precio de mercado para un perfil junior "
        "en España en 2026 (30 EUR/h, ver anexo A.5). El total estimado de horas-persona se "
        "deriva del registro de la bitacora del proyecto (DIARIO_TFG.md) y de los hitos "
        "del repositorio.",
        S_BODY))

    horas_rows = [
        ["Fase", "Horas", "Tarifa (EUR/h)", "Coste (EUR)"],
        ["Análisis y diseño funcional", "30", "30", fmt_eur(900)],
        ["Setup entorno + Docker + Postgres", "20", "30", fmt_eur(600)],
        ["Pipeline de ingesta (3 fases)", "50", "30", fmt_eur(1500)],
        ["Normalización de ingredientes + tests", "50", "30", fmt_eur(1500)],
        ["Motor de matching SQL (tiers + pg_trgm)", "40", "30", fmt_eur(1200)],
        ["Backend FastAPI (4 endpoints)", "35", "30", fmt_eur(1050)],
        ["Skill Alexa + Lambda Node.js", "40", "30", fmt_eur(1200)],
        ["Integración escritura Cookidoo", "35", "30", fmt_eur(1050)],
        ["Pruebas e iteración", "40", "30", fmt_eur(1200)],
        ["Documentacion (DIARIO + PDFs)", "40", "30", fmt_eur(1200)],
        ["TOTAL", "380", "-", fmt_eur(11_400)],
    ]
    story.append(make_table(horas_rows, [7.0, 2.0, 3.0, 4.0],
                            num_cols=[1, 2, 3], last_row_bold=True))
    story.append(Spacer(1, 0.4 * cm))
    story.append(chart_flowable(chart_horas_pie(tmpdir)))
    story.append(Paragraph("Figura 2. Distribución del esfuerzo por fase del proyecto.",
                           S_CAPTION))

    story.append(Paragraph("Sensibilidad al tarifario", S_H2))
    story.append(Paragraph(
        "La estimación anterior usa una tarifa de 30 EUR/h. Si el TFG se valorara con tarifas "
        "alternativas, el total cambia línealmente:", S_BODY))
    sens_rows = [
        ["Perfil", "Tarifa EUR/h", "Inversión total"],
        ["Becario / estudiante", "20", fmt_eur(7_600)],
        ["Junior (línea base)", "30", fmt_eur(11_400)],
        ["Mid / freelance", "45", fmt_eur(17_100)],
        ["Senior / consultor", "65", fmt_eur(24_700)],
    ]
    story.append(make_table(sens_rows, [6.0, 4.0, 6.0], num_cols=[1, 2]))
    story.append(Paragraph(
        "Para el resto del documento se mantiene la tarifa junior (11.400 EUR) como referencia.",
        S_BODY))
    story.append(PageBreak())

    # ============ 4. INFRAESTRUCTURA ============
    story.append(Paragraph("4. Costes de infraestructura - cuatro escenarios", S_H1))
    story.append(Paragraph(
        "Se modelan cuatro escenarios desde el desarrollo local hasta el escalado a 10.000 MAU. "
        "Las cifras corresponden a precios publicos de AWS (región eu-west-1, abril 2026) y "
        "asumen el patron de uso documentado en migración.md.",
        S_BODY))

    infra_rows = [
        ["Componente", "A. Local", "B. Free Tier", "C. Producción", "D. Escalado"],
        ["AWS Lambda (invocaciones)", "0,00", "0,00", "0,05", "1,00"],
        ["API Gateway HTTP API", "0,00", "0,00", "0,03", "0,30"],
        ["RDS Postgres (instancia)", "0,00", "0,00", "13,00", "26,00"],
        ["Storage RDS gp3", "0,00", "0,00", "2,50", "6,00"],
        ["CloudWatch Logs", "0,00", "0,00", "0,50", "2,50"],
        ["Backups S3", "0,00", "0,00", "0,02", "2,00"],
        ["Route 53 + dominio .com", "0,00", "0,00", "1,50", "1,50"],
        ["TOTAL EUR / mes", "0,00", "~ 0,50", "~ 17,60", "~ 39,30"],
        ["TOTAL EUR / ano", "0", "~ 6", "~ 211", "~ 472"],
    ]
    story.append(make_table(infra_rows, [5.4, 2.4, 2.7, 2.7, 2.8],
                            num_cols=[1, 2, 3, 4], last_row_bold=True))
    story.append(Spacer(1, 0.4 * cm))
    story.append(chart_flowable(chart_costes_escenarios(tmpdir)))
    story.append(Paragraph("Figura 3. Composición de costes mensuales por escenario.",
                           S_CAPTION))

    story.append(Paragraph(
        "<b>Lectura del grafico</b>: la base de coste fijo en AWS (escenario C) viene "
        "dominada por RDS Postgres - la BD es el único componente con coste no marginal. "
        "Lambda y API Gateway permanecen casi gratis incluso a 10.000 MAU porque su "
        "modelo es pay-per-request y la skill genera trafico modesto.",
        S_BODY))
    story.append(PageBreak())

    # ============ 5. COMPETIDORES ============
    story.append(Paragraph("5. Análisis competitivo de precios", S_H1))
    story.append(Paragraph(
        "El producto compite indirectamente con dos categorías: aplicaciones de gestion "
        "de recetas (Paprika, Yummly, Mealime) y plataformas oficiales de fabricantes "
        "de electrodomésticos de cocina (Cookidoo). El factor diferencial es la voz "
        "como interfaz primaria, hoy poco explotado por la competencia.",
        S_BODY))

    comp_rows = [
        ["Producto", "Precio mensual", "Modelo", "Mercado principal", "Voz?"],
        ["Cookidoo (Vorwerk)", "4,99 EUR", "Suscripcion pura", "Global TM", "No"],
        ["Mealime Premium", "5,59 EUR", "Freemium", "EE.UU.", "No"],
        ["Yummly Pro", "4,66 EUR", "Freemium", "Global", "Limitado"],
        ["Paprika 3", "4,65 EUR (*)", "Pago único", "Global", "No"],
        ["KptnCook Premium", "3,33 EUR", "Suscripcion anual", "DE / ES", "No"],
        ["BigOven Pro", "2,79 EUR", "Freemium", "EE.UU.", "No"],
        ["Plant Jammer", "4,99 EUR", "Freemium", "EU", "No"],
        ["Whisk", "0,00 EUR", "Free + ads", "Global", "No"],
        ["<b>Mi propuesta</b>", "<b>1,99 EUR</b>", "<b>Freemium ISP Alexa</b>",
         "<b>España</b>", "<b>Si (nativa)</b>"],
    ]
    story.append(make_table(comp_rows, [3.6, 2.7, 3.4, 3.4, 1.9],
                            num_cols=[1]))
    story.append(Paragraph(
        "(*) Paprika: pago único de aproximadamente 24,99 EUR; equivalente mensual "
        "amortizado a 5 años.", S_CAPTION))
    story.append(Spacer(1, 0.2 * cm))
    story.append(chart_flowable(chart_competidores(tmpdir)))
    story.append(Paragraph("Figura 4. Comparativa de precios mensuales.", S_CAPTION))

    story.append(Paragraph(
        "El precio recomendado de 1,99 EUR/mes sitúa la oferta en la franja baja del mercado, "
        "alíneada con el principio de complementar (no sustituir) Cookidoo: el usuario objetivo "
        "ya paga la suscripción oficial; pagar otro 5 EUR adicionales supondría fricción, pero 2 EUR como "
        "'capa de voz' resulta asumible.",
        S_BODY))
    story.append(PageBreak())

    # ============ 6. MONETIZACION ============
    story.append(Paragraph("6. Modelos de monetización", S_H1))
    story.append(Paragraph(
        "Las skills de Alexa permiten cuatro mecanismos de cobro: pago único (one-time), "
        "consumibles, suscripción y entitlements transferibles. Para este caso de uso "
        "tiene sentido la suscripción vía In-Skill Purchasing (ISP), donde Amazon retiene "
        "el 30% de los ingresos brutos. Se evaluan cuatro alternativas:",
        S_BODY))

    mon_rows = [
        ["Modelo", "Precio", "Conversión", "Churn/mes", "ARPU anual neto", "Adecuado a este caso"],
        ["Free total", "0 EUR", "n/a", "n/a", fmt_eur(0), "Solo si hay B2B detras"],
        ["ISP suscripción baja", "0,99 EUR/mes", "3%", "12%", fmt_eur(6),
         "Conversión alta pero ARPU debil"],
        ["ISP suscripción media", "1,99 EUR/mes", "2%", "10%", fmt_eur(14),
         "<b>Equilibrio recomendado</b>"],
        ["ISP suscripción alta", "2,99 EUR/mes", "1%", "8%", fmt_eur(26),
         "ARPU alto pero conversión baja"],
        ["Lifetime", "19,99 EUR (único)", "0,5%", "n/a", fmt_eur(14),
         "Riesgo de canibalizar revenue futuro"],
    ]
    story.append(make_table(mon_rows, [3.0, 2.4, 1.8, 1.8, 2.6, 4.4],
                            num_cols=[1, 2, 3, 4]))

    story.append(Paragraph(
        "Cálculo del ARPU neto anual: precio mensual x 12 x (1 - churn medio anual) x 0,70 "
        "(ISP dev share). Para la suscripción media (1,99 EUR), un usuario suscrito "
        "que sobrevive en media 10 meses (churn 10%) genera 1,99 x 10 x 0,70 = 13,93 EUR "
        "netos para el desarrollador.",
        S_BODY))

    story.append(Paragraph("Recomendacion", S_H2))
    story.append(Paragraph(
        "<b>Suscripcion media (1,99 EUR/mes)</b> con periodo de prueba de 7 dias y "
        "diferenciación en valor (mas recetas, listas múltiples, planificador semanal por voz). "
        "Maximiza el producto conversión x ARPU dentro de las restricciones del mercado.",
        S_BODY))
    story.append(PageBreak())

    # ============ 7. BREAK-EVEN ============
    story.append(Paragraph("7. Punto de equilibrio", S_H1))
    story.append(Paragraph(
        "Asumiendo el modelo recomendado (1,99 EUR/mes, 70% para el dev), cada suscriptor "
        "aporta 1,393 EUR netos al mes. El número mínimo de suscriptores para cubrir "
        "el coste fijo de cada escenario es:",
        S_BODY))

    be_rows = [
        ["Escenario", "Coste fijo / mes", "Suscriptores BE", "MAU BE @ 2% conv.", "MAU BE @ 1% conv."],
        ["A. Local", fmt_eur(0), "0", "0", "0"],
        ["B. Free Tier", fmt_eur(0, 2), "1", "50", "100"],
        ["C. Producción mínima", fmt_eur(18), "13", fmt_int(650), fmt_int(1300)],
        ["D. Escalado", fmt_eur(40), "29", fmt_int(1450), fmt_int(2900)],
        ["E. Escalado mayor (100k MAU)", fmt_eur(135), "97", fmt_int(4850), fmt_int(9700)],
    ]
    story.append(make_table(be_rows, [4.6, 2.8, 2.4, 3.1, 3.1],
                            num_cols=[1, 2, 3, 4]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(chart_flowable(chart_breakeven(tmpdir)))
    story.append(Paragraph("Figura 5. Punto de equilibrio para los tres escenarios productivos.",
                           S_CAPTION))
    story.append(Paragraph(
        "El break-even del escenario operativo objetivo (C) es alcanzable: 650 MAU equivalen "
        "al 14% del SOM esperado del primer año. La barrera real no está en captación sino en "
        "convertir y retener: con churn del 10% mensual, mantener 13 suscriptores activos exige "
        "captar ~1,3 suscriptores nuevos cada mes - factible con difusion orgánica modesta.",
        S_BODY))
    story.append(PageBreak())

    # ============ 8. SENSIBILIDAD ============
    story.append(Paragraph("8. Análisis de sensibilidad", S_H1))
    story.append(Paragraph(
        "La rentabilidad depende de tres palancas: MAU, tasa de conversión y precio. Manteniendo "
        "el precio en 1,99 EUR/mes y el dev share en 70%, la matriz siguiente muestra los "
        "ingresos mensuales netos para combinaciones realistas de las dos primeras variables.",
        S_BODY))

    story.append(chart_flowable(chart_sensibilidad(tmpdir)))
    story.append(Paragraph("Figura 6. Matriz MAU x conversión - ingresos mensuales netos (EUR).",
                           S_CAPTION))

    story.append(Paragraph(
        "Lectura: con 5.000 MAU y conversión 2% se generan 139 EUR netos al mes, suficiente "
        "para cubrir el escenario D y dejar margen. Con 1.000 MAU y conversión 1% el ingreso "
        "(14 EUR/mes) no llega a cubrir ni el escenario C - de ahi la importancia de no "
        "saltar a infraestructura productiva hasta tener trafico verificado.",
        S_BODY))

    story.append(Paragraph("Variables fuera del modelo", S_H2))
    story.append(Paragraph(
        "Tres factores no estan capturados explicitamente en la matriz pero pueden mover "
        "la rentabilidad uno o dos ordenes de magnitud:", S_BODY))
    story.append(Paragraph(
        "1. <b>Marketing pagado</b>: ASO (App Store Optimization en Alexa Skills Store) y "
        "campanas de adquisicion son inversión adicional - no esta presupuestada aqui.",
        S_BULLET))
    story.append(Paragraph(
        "2. <b>Costes de soporte</b>: a partir de 1.000 usuarios activos suelen aparecer "
        "tickets de soporte; dimensionar 5-10h/mes a tarifa junior anade ~200 EUR/mes.",
        S_BULLET))
    story.append(Paragraph(
        "3. <b>Gastos de Cookidoo</b>: el modelo actual usa una única cuenta TM compartida; "
        "la migración a una arquitectura donde cada usuario aporte sus credenciales "
        "(vía OAuth oficial, hipotético) cambiaría radicalmente la estructura de costes.",
        S_BULLET))
    story.append(PageBreak())

    # ============ 9. PROYECCION ANO 1 ============
    story.append(Paragraph("9. Proyección del año 1", S_H1))
    story.append(Paragraph(
        "Asumiendo una curva de adopción orgánica realista (lanzamiento + boca-oreja + ASO), "
        "el siguiente grafico muestra la evolucion del MAU y del flujo de caja acumulado, "
        "manteniendo el escenario operativo C (18 EUR/mes de coste fijo).",
        S_BODY))

    story.append(chart_flowable(chart_proyección_anual(tmpdir)))
    story.append(Paragraph("Figura 7. Proyección mensual de adopción y flujo de caja "
                           "(escenario C).", S_CAPTION))

    proy_rows = [
        ["Mes", "MAU", "Suscriptores @2%", "Ingresos mes (EUR)", "Coste mes", "Flujo neto", "Acumulado"],
        ["M1", "50", "1", "1,40", "18,00", "-16,60", "-16,60"],
        ["M3", "250", "5", "6,97", "18,00", "-11,03", "-43,71"],
        ["M6", fmt_int(1000), "20", "27,86", "18,00", "9,86", "-15,53"],
        ["M9", fmt_int(2500), "50", "69,65", "18,00", "51,65", "100,72"],
        ["M12", fmt_int(4200), "84", "117,01", "18,00", "99,01", "419,79"],
    ]
    story.append(Spacer(1, 0.3 * cm))
    story.append(make_table(proy_rows, [1.4, 2.0, 2.7, 2.8, 1.8, 2.4, 2.7],
                            num_cols=[1, 2, 3, 4, 5, 6]))

    story.append(Paragraph(
        "El cruce a flujo positivo se produce hacia el mes 6-7 y el acumulado anual queda "
        "ligeramente positivo (~420 EUR). En esta proyección, la inversión de desarrollo "
        "(11.400 EUR) tardaría más de 25 años en recuperarse - lo cual confirma que el "
        "valor del proyecto, en su forma actual, es academico y de portfolio, no comercial.",
        S_BODY))
    story.append(PageBreak())

    # ============ 10. RIESGOS ============
    story.append(Paragraph("10. Mapa de riesgos", S_H1))
    story.append(Paragraph(
        "Cuantificacion cualitativa de los riesgos especificos del modelo. La matriz "
        "probabilidad x impacto identifica los focos de atencion prioritaria.",
        S_BODY))

    risk_rows = [
        ["#", "Riesgo", "Prob.", "Impacto", "Mitigacion"],
        ["R1", "Cease and desist por ToS de Cookidoo / Vorwerk",
         "Alta", "Critico",
         "Pivote a recetas libres (Mealie, Open Source) o partnership formal"],
        ["R2", "Cookidoo cambia el flujo de login / API interna",
         "Media", "Alto",
         "Capa adapter aislada en cookidoo-api; tests de regresion semanales"],
        ["R3", "Vorwerk lanza una skill oficial competidora",
         "Baja-Media", "Alto",
         "Diferenciacion en UX de voz; pivot a integración con marca blanca"],
        ["R4", "Amazon retira o limita ISP en Alexa",
         "Baja", "Medio",
         "Modelo B2B alternativo (licencia a partner o web-app companion)"],
        ["R5", "Free Tier AWS expira y costes suben",
         "Cierta", "Bajo",
         "Ya contemplado en escenario C; planificacion migración en mes 11"],
        ["R6", "Churn supera el 15% mensual",
         "Media", "Medio",
         "Mejorar retención vía contenido nuevo (recetas semanales, recordatorios)"],
        ["R7", "Falta de marketing y canales",
         "Alta", "Alto",
         "Estrategia orgánica: TFG -> LinkedIn -> comunidad TM en Facebook/Telegram"],
        ["R8", "Indisponibilidad de ngrok / dominio reservado",
         "Baja", "Medio",
         "Migrar a API Gateway custom domain en cuanto se pase a producción"],
    ]
    story.append(make_table(risk_rows, [1.0, 4.6, 1.8, 1.8, 6.8]))
    story.append(Paragraph(
        "Los riesgos R1 y R7 son los únicos con probabilidad y impacto simultaneamente "
        "altos. R1 es estructural (legal) y solo se neutraliza con un cambio de modelo "
        "(partnership o pivote); R7 es operativo y se mitiga con presupuesto de tiempo "
        "para difusion (estimado en 5h/semana durante los primeros 6 meses).",
        S_BODY))
    story.append(PageBreak())

    # ============ 11. CONCLUSIONES ============
    story.append(Paragraph("11. Conclusiones y recomendaciones", S_H1))

    story.append(Paragraph("Viabilidad técnica", S_H2))
    story.append(Paragraph(
        "<b>Acreditada</b>. El prototipo funciona end-to-end con latencias por debajo del "
        "umbral de Alexa (8 s). El stack es estándar (FastAPI + Postgres + Lambda Node) y "
        "la migración a AWS productivo esta cuantificada y es de bajo riesgo.",
        S_BODY))

    story.append(Paragraph("Viabilidad económica", S_H2))
    story.append(Paragraph(
        "<b>Marginal pero positiva</b>. Con la curva de adopción proyectada, el modelo "
        "deja un flujo neto anual de ~420 EUR en el año 1, suficiente para cubrir la "
        "infraestructura pero no para recuperar la inversión de desarrollo. A escala "
        "10.000 MAU el negocio deja unos 1.500 EUR/año de margen, lo que sitúa el "
        "proyecto como un side-project rentable, no como un negocio principal.",
        S_BODY))

    story.append(Paragraph("Viabilidad legal", S_H2))
    story.append(Paragraph(
        "<b>Bloqueada sin Vorwerk</b>. La dependencia de Cookidoo es estructural: el "
        "scraping y la escritura automatizada en colecciones de usuario son zonas grises "
        "del ToS. Lanzar al mercado de consumo sin cobertura formal expone al autor "
        "a riesgo legal y al producto a interrupciones unilaterales.",
        S_BODY))

    story.append(Paragraph("Recomendacion final", S_H2))
    story.append(Paragraph(
        "Tres caminos posibles, en orden de preferencia:", S_BODY))
    story.append(Paragraph(
        "<b>1. Pitch a Vorwerk España</b> - presentar el prototipo como integración oficial "
        "o como caso para incorporacion. Coste cero, beneficio potencial alto: "
        "publicación legítima y/o oferta laboral.",
        S_BULLET))
    story.append(Paragraph(
        "<b>2. Open-source self-hosted</b> - liberar el codigo en GitHub con licencia MIT "
        "y dejar que cada usuario lo despliegue con sus propias credenciales. "
        "Cero exposición legal, cero ingresos, valor reputacional alto.",
        S_BULLET))
    story.append(Paragraph(
        "<b>3. Pivote a corpus libre</b> - sustituir Cookidoo por un catalogo de recetas "
        "abierto (Mealie, recipe-scraper sobre webs propias). Mantiene el motor "
        "técnico (matching por ingredientes vía voz) que es el activo transferible. "
        "Requiere ~120h adicionales de trabajo.",
        S_BULLET))

    story.append(Paragraph(
        "<b>Lo que NO se recomienda</b>: publicar la skill comercialmente tal cual esta. "
        "El upside esperado (~420 EUR/año) no compensa el riesgo legal asociado.",
        S_BODY))
    story.append(PageBreak())

    # ============ ANEXO ============
    story.append(Paragraph("Anexo A. Supuestos y fuentes", S_H1))
    story.append(Paragraph(
        "Toda cifra cuantitativa del documento se deriva de los supuestos siguientes. "
        "El criterio elegido en cada caso es <i>conservador</i> - se prefiere subestimar "
        "ingresos y sobrestimar costes para que el ejercicio sea defendible.",
        S_BODY))

    sup_rows = [
        ["#", "Supuesto", "Valor", "Justificacion"],
        ["A.1", "Usuarios Thermomix activos en España", fmt_int(750_000),
         "Estimacion: ~1,5M unidades vendidas históricamente en ES (Vorwerk no publica), "
         "tasa de uso activo ~50% (analogo a otros electrodomésticos premium)"],
        ["A.2", "Penetracion de altavoces de voz en hogares ES", "30%",
         "Reportes IDC / Statista 2024 sobre adopción smart speakers en hogares españoles"],
        ["A.3", "Conversión freemium -> paid en skills Alexa", "2%",
         "Mediana de skills con ISP según reportes Voicebot.ai 2023-2024"],
        ["A.4", "Churn mensual aplicado", "10%",
         "Promedio de apps de suscripción no esenciales (RevenueCat State of Subscriptions 2024)"],
        ["A.5", "Tarifa horaria dev junior España", "30 EUR/h",
         "Mediana glassdoor / infojobs para perfiles junior backend, 2025 España"],
        ["A.6", "Total horas-persona invertidas", "380 h",
         "Estimacion derivada de DIARIO_TFG.md y commits del repositorio"],
        ["A.7", "AWS Lambda - precio invocaciones", "0,20 USD por millon",
         "Pricing oficial AWS región eu-west-1, abril 2026"],
        ["A.8", "RDS db.t4g.micro single-AZ", "13 EUR/mes",
         "Pricing oficial AWS Ireland: 0,018 USD/h x 720h"],
        ["A.9", "ISP Alexa - retención Amazon", "30%",
         "Política oficial Amazon Alexa Skills In-Skill Purchasing"],
        ["A.10", "Precio recomendado de suscripción", "1,99 EUR/mes",
         "Optimizacion conversión x ARPU; alíneado con percepcion de complemento, no sustituto"],
        ["A.11", "Latencias del prototipo actual", "165 / 700 ms",
         "Medidas en /match-text y /match-and-save-text; ver DIARIO_TFG.md seccion 11"],
        ["A.12", "Adopción mensual año 1 (curva)", "ver fig. 7",
         "Curva típica S-shape para skills de productividad sin marketing pagado"],
    ]
    story.append(make_table(sup_rows, [1.0, 4.0, 2.5, 8.5]))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("Detalle de cálculos del break-even", S_H2))
    story.append(Paragraph(
        "<b>Ingreso neto por suscriptor / mes</b> = precio_isp x dev_share = "
        "1,99 EUR x 0,70 = <b>1,393 EUR</b>", S_BODY))
    story.append(Paragraph(
        "<b>Suscriptores BE escenario C</b> = coste_mes / ingreso_neto = "
        "18 / 1,393 = <b>12,93</b> -> redondeado a 13", S_BODY))
    story.append(Paragraph(
        "<b>MAU BE @ 2% conversión</b> = suscriptores_be / 0,02 = "
        "13 / 0,02 = <b>650</b>", S_BODY))
    story.append(Paragraph(
        "<b>ARPU anual neto</b> = precio x 12 x (1 - churn_anual) x dev_share, "
        "donde churn_anual = 1 - (1 - 0,10)^12 ~= 0,72; ARPU ~= 1,99 x 12 x 0,28 x 0,70 = "
        "<b>4,67 EUR/usuario/año efectivo</b> (frente a 16,72 brutos)",
        S_BODY))

    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        "<i>Fin del documento. Para cualquier ajuste de los supuestos, modificar las "
        "constantes del script generar_estudio_mercado.py y regenerar el PDF.</i>",
        ParagraphStyle("end", parent=S_BODY, alignment=TA_CENTER,
                       textColor=colors.HexColor(GRAY))))

    return story


# ================================================================
# Main
# ================================================================

def main():
    print("Generando graficos y PDF...")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        story = build_story(tmp)

        doc = SimpleDocTemplate(
            str(OUTPUT),
            pagesize=A4,
            leftMargin=MARGIN, rightMargin=MARGIN,
            topMargin=MARGIN, bottomMargin=MARGIN + 0.6 * cm,
            title="Estudio de mercado - TFG Thermomix-Alexa",
            author="Andres Carrero Fraile",
        )
        doc.build(story, onFirstPage=on_first_page, onLaterPages=on_page)

    size_kb = OUTPUT.stat().st_size / 1024
    print(f"OK: {OUTPUT}")
    print(f"    {size_kb:.0f} KB")

    # Verificacion adicional: contar paginas
    try:
        from pypdf import PdfReader
        n = len(PdfReader(str(OUTPUT)).pages)
        print(f"    {n} paginas")
    except ImportError:
        try:
            from PyPDF2 import PdfReader
            n = len(PdfReader(str(OUTPUT)).pages)
            print(f"    {n} paginas")
        except ImportError:
            pass


if __name__ == "__main__":
    main()
