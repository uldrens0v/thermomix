"""Genera Documentacion_TFG_Thermomix.pdf con diagramas y formato profesional.

Ejecutar: python generar_pdf_tfg.py
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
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

# ── Paleta ────────────────────────────────────────────────────────────────────
PRIMARY = "#1F4E79"
ACCENT = "#E07A1F"
GREEN = "#3F8E3F"
RED = "#C0392B"
GRAY = "#6B7280"
LIGHT_BG = "#EEF2F7"
BLOCK_USER = "#FFE0B2"
BLOCK_ALEXA = "#BBDEFB"
BLOCK_LAMBDA = "#C8E6C9"
BLOCK_API = "#D1C4E9"
BLOCK_DB = "#FFCCBC"
BLOCK_EXT = "#F5F5F5"


def _box(ax, x, y, w, h, text, face, edge=PRIMARY, fontsize=10, fontweight="bold"):
    rect = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.04,rounding_size=0.15",
        linewidth=1.4, edgecolor=edge, facecolor=face,
    )
    ax.add_patch(rect)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center",
        fontsize=fontsize, fontweight=fontweight,
        color="#1A1A1A",
    )


def _arrow(ax, x1, y1, x2, y2, label=None, color=PRIMARY, style="-|>", lw=1.6, label_offset=(0, 0.2)):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle=style, mutation_scale=18,
        linewidth=lw, color=color,
    )
    ax.add_patch(arr)
    if label:
        mx, my = (x1 + x2) / 2 + label_offset[0], (y1 + y2) / 2 + label_offset[1]
        ax.text(mx, my, label, ha="center", va="center",
                fontsize=8.5, color=color, style="italic")


def _setup_axes(ax, xlim, ylim):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")


# ── Diagramas ─────────────────────────────────────────────────────────────────

def diagrama_arquitectura_general(path):
    fig, ax = plt.subplots(figsize=(11, 5.5))
    _setup_axes(ax, (0, 22), (0, 11))

    _box(ax, 0.5, 4.5, 3, 2, "Usuario\n(voz)", BLOCK_USER, fontsize=11)
    _box(ax, 5, 4.5, 3.5, 2, "Skill Alexa\n(NLU + ASR)", BLOCK_ALEXA)
    _box(ax, 10, 4.5, 3.5, 2, "AWS Lambda\nNode.js", BLOCK_LAMBDA)
    _box(ax, 15, 4.5, 3.5, 2, "Backend HTTP\nFastAPI", BLOCK_API)
    _box(ax, 19.5, 7.5, 2.5, 2, "Postgres\n(catálogo)", BLOCK_DB)
    _box(ax, 19.5, 1.5, 2.5, 2, "Cookidoo\nAPI", BLOCK_EXT, edge=GRAY)

    _arrow(ax, 3.5, 5.5, 5, 5.5, "audio")
    _arrow(ax, 8.5, 5.5, 10, 5.5, "intent JSON")
    _arrow(ax, 13.5, 5.5, 15, 5.5, "POST /match-text")
    _arrow(ax, 18.5, 6, 19.5, 8.0, "psycopg")
    _arrow(ax, 18.5, 5, 19.5, 2.5, "ingest.py", color=GRAY, label_offset=(-1.2, -0.15))
    _arrow(ax, 15, 5.5, 13.5, 5.5, "JSON (recetas)", color=ACCENT, lw=1.4, label_offset=(0, -0.5))
    _arrow(ax, 10, 5.5, 8.5, 5.5, "speak()", color=ACCENT, lw=1.4, label_offset=(0, -0.5))
    _arrow(ax, 5, 5.5, 3.5, 5.5, "audio TTS", color=ACCENT, lw=1.4, label_offset=(0, -0.5))

    ax.text(11, 10, "Arquitectura general del sistema",
            ha="center", fontsize=14, fontweight="bold", color=PRIMARY)
    ax.text(11, 9.3, "Flujo de ida (azul) y vuelta (naranja)",
            ha="center", fontsize=10, color=GRAY, style="italic")

    plt.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close()


def diagrama_pipeline_ingesta(path):
    fig, ax = plt.subplots(figsize=(11, 5))
    _setup_axes(ax, (0, 22), (0, 9))

    _box(ax, 0.5, 3, 5, 3, "Fase 1\nDescubrir IDs",
         "#FFF9C4", fontsize=11)
    ax.text(3, 2.3, "Endpoint público\ncookidoo.es/search", ha="center",
            fontsize=8, color=GRAY, style="italic")

    _box(ax, 8, 3, 5, 3, "Fase 2\nDescargar detalles",
         "#FFE0B2", fontsize=11)
    ax.text(10.5, 2.3, "SDK + HTTP raw\n(filtra idioma)", ha="center",
            fontsize=8, color=GRAY, style="italic")

    _box(ax, 15.5, 3, 5, 3, "Fase 3\nPersistir",
         "#C8E6C9", fontsize=11)
    ax.text(18, 2.3, "psycopg async\nUPSERT idempotente", ha="center",
            fontsize=8, color=GRAY, style="italic")

    _arrow(ax, 5.5, 4.5, 8, 4.5, "lista de IDs")
    _arrow(ax, 13, 4.5, 15.5, 4.5, "JSON crudo (es)")

    ax.text(11, 8, "Pipeline de ingesta (ingest.py)",
            ha="center", fontsize=14, fontweight="bold", color=PRIMARY)
    ax.text(11, 7.2, "Tres fases asíncronas con oversample 1.6× para compensar descarte de PT",
            ha="center", fontsize=10, color=GRAY, style="italic")

    plt.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close()


def diagrama_tiers_matching(path):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    _setup_axes(ax, (0, 20), (0, 8))

    _box(ax, 0.5, 5, 5, 1.8, "Tier 1 — exacto\npeso 1.0", "#C8E6C9", fontsize=10)
    _box(ax, 0.5, 2.8, 5, 1.8, "Tier 2 — variant_of\npeso 0.6", "#FFE0B2", fontsize=10)
    _box(ax, 0.5, 0.6, 5, 1.8, "Tier 3 — derived_from\npeso 0.3", "#FFCCBC", fontsize=10)

    examples = [
        ("'pollo' → pollo", 5.9, 6.1),
        ("'pollo' → pollo de corral", 5.9, 3.7),
        ("'pollo' → caldo de pollo", 5.9, 1.5),
    ]
    for txt, x, y in examples:
        ax.text(x, y, txt, fontsize=10, color="#1A1A1A", va="center")

    _box(ax, 13, 3, 6.5, 2.5, "match_recipes()\nGROUP BY recipe_id, qlemma\nMAX(weight)",
         BLOCK_API, fontsize=10)
    _arrow(ax, 11.5, 5.9, 13, 4.7, color=GREEN)
    _arrow(ax, 11.5, 3.7, 13, 4.2, color=ACCENT)
    _arrow(ax, 11.5, 1.5, 13, 3.7, color=RED)

    ax.text(10, 7.5, "Sistema de matching por tiers",
            ha="center", fontsize=14, fontweight="bold", color=PRIMARY)

    plt.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close()


def diagrama_decision_alexa(path):
    fig, ax = plt.subplots(figsize=(11, 6))
    _setup_axes(ax, (0, 22), (0, 12))

    # 3 opciones en columna
    _box(ax, 0.5, 7.5, 6.5, 3,
         "A. Slot libre + split en Lambda",
         "#FFCDD2", edge=RED, fontsize=10)
    ax.text(3.75, 6.5, "Falla con multipalabra\ny conjunciones omitidas", ha="center",
            fontsize=8.5, color=RED, style="italic")
    ax.text(3.75, 5.9, "✗ DESCARTADA", ha="center", fontsize=9,
            fontweight="bold", color=RED)

    _box(ax, 8, 7.5, 6.5, 3,
         "B. Slot type custom\nhardcodeado",
         "#FFE0B2", edge=ACCENT, fontsize=10)
    ax.text(11.25, 6.5, "Duplica catálogo:\nBD vs modelo Alexa", ha="center",
            fontsize=8.5, color=ACCENT, style="italic")
    ax.text(11.25, 5.9, "✗ DESCARTADA", ha="center", fontsize=9,
            fontweight="bold", color=ACCENT)

    _box(ax, 15.5, 7.5, 6, 3,
         "C. AMAZON.SearchQuery\n+ tokenización en backend",
         "#C8E6C9", edge=GREEN, fontsize=10)
    ax.text(18.5, 6.5, "BD = única fuente\nde verdad", ha="center",
            fontsize=8.5, color=GREEN, style="italic")
    ax.text(18.5, 5.9, "✓ ELEGIDA", ha="center", fontsize=9,
            fontweight="bold", color=GREEN)

    _box(ax, 6, 1.5, 10, 2.5,
         "Frase libre del usuario\n→ POST /match-text {text}\n→ greedy n-grama vs catálogo",
         BLOCK_API, fontsize=10)
    _arrow(ax, 18.5, 7.5, 14, 4, color=GREEN, lw=2)

    ax.text(11, 11.3, "Decisión del modelo de interacción",
            ha="center", fontsize=14, fontweight="bold", color=PRIMARY)

    plt.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close()


def diagrama_greedy_ngramas(path):
    fig, ax = plt.subplots(figsize=(11, 5))
    _setup_axes(ax, (0, 22), (0, 9))

    text_in = '"tengo pollo garbanzos y pimiento rojo"'
    ax.text(11, 8.2, text_in, ha="center", fontsize=11,
            fontweight="bold", color=PRIMARY,
            bbox=dict(boxstyle="round,pad=0.5", facecolor=LIGHT_BG, edgecolor=PRIMARY))

    tokens = ["tengo", "pollo", "garbanzos", "y", "pimiento", "rojo"]
    decisions = [
        ("descartado", "stop word", RED),
        ("pollo", "lemma OK", GREEN),
        ("garbanzo", "canonicalize\n→ singular", GREEN),
        ("descartado", "stop word", RED),
        ("pimiento rojo", "2-grama\npreferido", GREEN),
        ("(consumido)", "—", GRAY),
    ]

    x0 = 1
    for i, (tok, dec) in enumerate(zip(tokens, decisions)):
        x = x0 + i * 3.4
        _box(ax, x, 4.5, 3, 1.4, tok, "#E3F2FD", fontsize=10)
        result_color = dec[2]
        ax.text(x + 1.5, 3.6, dec[0], ha="center", fontsize=9.5,
                fontweight="bold", color=result_color)
        ax.text(x + 1.5, 2.9, dec[1], ha="center", fontsize=8,
                color=GRAY, style="italic")

    ax.text(11, 1.3,
            "matched = ['pollo', 'garbanzo', 'pimiento rojo']  ·  not_found = []",
            ha="center", fontsize=10, fontweight="bold", color=GREEN)

    ax.text(11, 0.3, "Stop words: y, e, con, tengo, hay, recetas… (NO 'de': forma compuestos)",
            ha="center", fontsize=8, color=GRAY, style="italic")

    plt.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close()


def diagrama_arquitectura_aws(path):
    fig, ax = plt.subplots(figsize=(11, 7))
    _setup_axes(ax, (0, 22), (0, 14))

    _box(ax, 0.5, 6, 2.5, 2, "Usuario", BLOCK_USER, fontsize=10)
    _box(ax, 4, 6, 3, 2, "Alexa\nSkill", BLOCK_ALEXA, fontsize=10)
    _box(ax, 8, 6, 3.5, 2, "Lambda\n(Node 20)\nskill handler", BLOCK_LAMBDA, fontsize=9)
    _box(ax, 12.5, 6, 3.5, 2, "API Gateway\nHTTP API", "#D1C4E9", fontsize=9)
    _box(ax, 17, 6, 4.5, 2, "Lambda\n(Python 3.12)\nFastAPI + Mangum", BLOCK_API, fontsize=9)

    _box(ax, 17.5, 11, 3.5, 2, "RDS\nProxy", "#FFCCBC", fontsize=9)
    _box(ax, 17.5, 1.5, 3.5, 2, "RDS Postgres\nt4g.micro",
         BLOCK_DB, fontsize=9)

    _box(ax, 4, 11, 4, 2, "EventBridge\ncron diario", "#FFF9C4", fontsize=9)
    _box(ax, 9, 11, 4, 2, "Lambda\ningest.py", BLOCK_LAMBDA, fontsize=9)

    _box(ax, 0.5, 1, 4, 2.5, "Secrets Manager\n/ SSM", "#E1BEE7", fontsize=9)
    _box(ax, 5.5, 1, 5, 2.5, "CloudWatch\nLogs + Metrics", BLOCK_EXT,
         edge=GRAY, fontsize=9)

    _arrow(ax, 3, 7, 4, 7)
    _arrow(ax, 7, 7, 8, 7)
    _arrow(ax, 11.5, 7, 12.5, 7)
    _arrow(ax, 16, 7, 17, 7)
    _arrow(ax, 19, 8, 19, 11, label="conn pool")
    _arrow(ax, 19, 11, 19, 3.5, color=GRAY)

    _arrow(ax, 8, 12, 9, 12)
    _arrow(ax, 13, 12, 17.5, 11.5, color=GRAY)

    ax.text(11, 13.3, "Arquitectura objetivo en AWS",
            ha="center", fontsize=14, fontweight="bold", color=PRIMARY)

    plt.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close()


def diagrama_persistencia_favoritos(path):
    fig, ax = plt.subplots(figsize=(11, 6))
    _setup_axes(ax, (0, 22), (0, 12))

    _box(ax, 0.5, 5, 3.5, 2.5, "Usuario\n(Alexa)", BLOCK_USER, fontsize=10)
    _box(ax, 5, 5, 3.5, 2.5, "Skill\nLambda", BLOCK_LAMBDA, fontsize=10)

    _box(ax, 10, 8.5, 5, 2.5,
         "Persistent\nAttributes\n(DynamoDB built-in)",
         "#C8E6C9", fontsize=9)
    ax.text(12.5, 7.8, "userId → JSON", ha="center", fontsize=8, color=GRAY)
    ax.text(12.5, 7.3, "Gratis hasta 25 GB", ha="center", fontsize=8,
            color=GREEN, style="italic")

    _box(ax, 10, 5, 5, 2.5,
         "DynamoDB propio\n+ TTL/GSI", "#FFE0B2", fontsize=9)
    ax.text(12.5, 4.3, "Más control, mismo coste para TFG",
            ha="center", fontsize=8, color=GRAY, style="italic")

    _box(ax, 10, 1.5, 5, 2.5,
         "RDS\n(tabla user_favorites)", BLOCK_DB, fontsize=9)
    ax.text(12.5, 0.8,
            "Requiere account linking\n+ user_id estable",
            ha="center", fontsize=8, color=GRAY, style="italic")

    _box(ax, 17, 5, 4.5, 2.5, "✓ Recomendada\npara TFG",
         "#E8F5E9", edge=GREEN, fontsize=10, fontweight="bold")

    _arrow(ax, 4, 6.25, 5, 6.25)
    _arrow(ax, 8.5, 7.5, 10, 9.5)
    _arrow(ax, 8.5, 6.25, 10, 6.25, color=GRAY)
    _arrow(ax, 8.5, 5, 10, 3, color=GRAY)
    _arrow(ax, 15, 9.5, 17, 6.25, color=GREEN)

    ax.text(11, 11.3, "Permanencia de datos del usuario (favoritos)",
            ha="center", fontsize=14, fontweight="bold", color=PRIMARY)

    plt.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close()


# ── PDF ───────────────────────────────────────────────────────────────────────

def _make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="TFGTitle", parent=styles["Title"],
        fontSize=26, leading=32, textColor=colors.HexColor(PRIMARY),
        alignment=TA_CENTER, spaceAfter=18))
    styles.add(ParagraphStyle(
        name="TFGSubtitle", parent=styles["Normal"],
        fontSize=13, leading=18, textColor=colors.HexColor(GRAY),
        alignment=TA_CENTER, spaceAfter=12))
    styles.add(ParagraphStyle(
        name="TFGAuthor", parent=styles["Normal"],
        fontSize=12, leading=18, textColor=colors.HexColor("#2C2C2C"),
        alignment=TA_CENTER, spaceAfter=6))
    styles.add(ParagraphStyle(
        name="H1", parent=styles["Heading1"],
        fontSize=18, leading=24, textColor=colors.HexColor(PRIMARY),
        spaceBefore=18, spaceAfter=10))
    styles.add(ParagraphStyle(
        name="H2", parent=styles["Heading2"],
        fontSize=13, leading=18, textColor=colors.HexColor(PRIMARY),
        spaceBefore=12, spaceAfter=6))
    styles.add(ParagraphStyle(
        name="Body", parent=styles["BodyText"],
        fontSize=10.2, leading=15, alignment=TA_JUSTIFY,
        spaceAfter=8))
    styles.add(ParagraphStyle(
        name="Caption", parent=styles["Normal"],
        fontSize=9, leading=12, textColor=colors.HexColor(GRAY),
        alignment=TA_CENTER, spaceAfter=14, italic=True))
    styles.add(ParagraphStyle(
        name="CodeBlock", parent=styles["Code"],
        fontSize=8.5, leading=11, textColor=colors.HexColor("#1A1A1A"),
        backColor=colors.HexColor(LIGHT_BG),
        borderColor=colors.HexColor("#CCCCCC"),
        borderWidth=0.5, borderPadding=6, leftIndent=4, rightIndent=4,
        spaceBefore=4, spaceAfter=10))
    return styles


def _img(path, width_cm=16):
    img = Image(path, width=width_cm * cm, height=None)
    iw, ih = img.imageWidth, img.imageHeight
    img.drawWidth = width_cm * cm
    img.drawHeight = (width_cm * cm) * (ih / iw)
    return img


def _table_simple(data, col_widths=None, header_color=PRIMARY):
    t = Table(data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_color)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
            [colors.white, colors.HexColor("#F5F8FB")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 1), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
    ]))
    return t


def _on_page(canvas, doc):
    canvas.saveState()
    page_num = canvas.getPageNumber()
    if page_num == 1:
        canvas.restoreState()
        return
    canvas.setStrokeColor(colors.HexColor(PRIMARY))
    canvas.setLineWidth(0.6)
    canvas.line(2 * cm, 1.7 * cm, A4[0] - 2 * cm, 1.7 * cm)
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(colors.HexColor(GRAY))
    canvas.drawString(2 * cm, 1.2 * cm,
                      "Documentación TFG — Asistente conversacional Thermomix-Alexa")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"{page_num}")
    canvas.restoreState()


def _portada(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.HexColor(PRIMARY))
    canvas.rect(0, A4[1] - 5.5 * cm, A4[0], 5.5 * cm, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor(ACCENT))
    canvas.rect(0, A4[1] - 5.6 * cm, A4[0], 0.15 * cm, fill=1, stroke=0)
    canvas.restoreState()


def build_pdf(output_path):
    tmpdir = Path(tempfile.mkdtemp(prefix="tfg_pdf_"))
    p_arq = tmpdir / "arq.png"
    p_ing = tmpdir / "ing.png"
    p_tier = tmpdir / "tier.png"
    p_dec = tmpdir / "dec.png"
    p_grd = tmpdir / "grd.png"
    p_aws = tmpdir / "aws.png"
    p_fav = tmpdir / "fav.png"

    diagrama_arquitectura_general(p_arq)
    diagrama_pipeline_ingesta(p_ing)
    diagrama_tiers_matching(p_tier)
    diagrama_decision_alexa(p_dec)
    diagrama_greedy_ngramas(p_grd)
    diagrama_arquitectura_aws(p_aws)
    diagrama_persistencia_favoritos(p_fav)

    s = _make_styles()
    doc = SimpleDocTemplate(
        str(output_path), pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2.2 * cm,
        title="Documentación TFG — Thermomix-Alexa",
        author="Andrés Carrero Fraile",
    )
    story = []

    # ── Portada ───────────────────────────────────────────────────────────────
    story.append(Spacer(1, 6.5 * cm))
    story.append(Paragraph("Asistente conversacional<br/>Thermomix-Alexa", s["TFGTitle"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "Búsqueda de recetas Cookidoo por voz mediante un<br/>"
        "pipeline de matching por ingredientes",
        s["TFGSubtitle"]))
    story.append(Spacer(1, 4 * cm))
    story.append(Paragraph("Andrés Carrero Fraile", s["TFGAuthor"]))
    story.append(Paragraph("Trabajo de Fin de Grado", s["TFGAuthor"]))
    story.append(Paragraph("Documentación técnica · 25 de abril de 2026", s["TFGAuthor"]))
    story.append(PageBreak())

    # ── 1. Resumen ────────────────────────────────────────────────────────────
    story.append(Paragraph("1. Resumen ejecutivo", s["H1"]))
    story.append(Paragraph(
        "El proyecto desarrolla un sistema que permite a un usuario de Thermomix consultar, "
        "mediante voz a través de una skill de Alexa, qué recetas oficiales de Cookidoo puede "
        "preparar con los ingredientes que tiene disponibles. La lógica de búsqueda se apoya "
        "en una <b>base de datos local</b> con el catálogo normalizado de recetas, ya que la "
        "API oficial de Cookidoo trabaja por identificador y no ofrece búsqueda inversa por "
        "ingrediente.",
        s["Body"]))
    story.append(Paragraph(
        "El sistema actual está en fase de desarrollo local end-to-end. La capa de voz está "
        "operativa contra un backend FastAPI expuesto vía ngrok, y se ha definido un plan de "
        "migración a AWS para llevarlo a producción.",
        s["Body"]))

    story.append(Paragraph("Cifras del estado actual", s["H2"]))
    story.append(_table_simple([
        ["Magnitud", "Valor"],
        ["Recetas en catálogo", "300"],
        ["Lemmas canónicos de ingrediente", "668"],
        ["Enlaces receta ↔ ingrediente", "4 489"],
        ["Idioma del catálogo", "100% español (filtrado)"],
        ["Latencia /match-text observada", "~165 ms"],
        ["Tiempo medio de ingesta completa", "~3 minutos"],
    ], col_widths=[8 * cm, 6 * cm]))
    story.append(PageBreak())

    # ── 2. Arquitectura general ───────────────────────────────────────────────
    story.append(Paragraph("2. Arquitectura general", s["H1"]))
    story.append(Paragraph(
        "El sistema se compone de cinco bloques con responsabilidades disjuntas. La voz del "
        "usuario llega a la skill de Alexa, que la convierte en una intención estructurada y "
        "la pasa a una función Lambda. Esta Lambda actúa como cliente HTTP del backend, donde "
        "vive toda la lógica de matching y de acceso a datos. El backend consulta la base de "
        "datos local —poblada periódicamente por un proceso de ingesta— y devuelve la lista "
        "rankeada de recetas. La Lambda formula la respuesta hablada y Alexa la sintetiza.",
        s["Body"]))
    story.append(_img(p_arq, 16))
    story.append(Paragraph(
        "Figura 1: flujo de ida (azul) recoge la consulta del usuario; flujo de vuelta "
        "(naranja) entrega la respuesta sintetizada.", s["Caption"]))

    story.append(Paragraph("Decisiones clave de la arquitectura", s["H2"]))
    story.append(Paragraph(
        "<b>Backend separado de la Lambda de Alexa.</b> La Lambda solo orquesta la conversación; "
        "todo el conocimiento de dominio (canonicalización de ingredientes, ranking, búsqueda) "
        "vive en el backend. Esto desacopla la capa conversacional del modelo de datos y "
        "permite reutilizar el mismo backend desde, por ejemplo, una app web o un bot de "
        "Telegram en el futuro.",
        s["Body"]))
    story.append(Paragraph(
        "<b>Base de datos como única fuente de verdad.</b> El catálogo de ingredientes vive en "
        "Postgres y solo allí. Ni el modelo de Alexa ni la Lambda contienen vocabulario "
        "hardcodeado. Añadir un ingrediente en la BD lo hace inmediatamente reconocible por "
        "el sistema, sin reconstruir nada.",
        s["Body"]))
    story.append(PageBreak())

    # ── 3. Etapa local ────────────────────────────────────────────────────────
    story.append(Paragraph("3. Etapa local: implementación actual", s["H1"]))
    story.append(Paragraph(
        "Toda la pila se ejecuta en una máquina Windows. El propósito de esta etapa es "
        "validar el diseño completo —matching, normalización, integración con Alexa— sin "
        "incurrir en costes de cloud durante el desarrollo.",
        s["Body"]))

    story.append(Paragraph("Componentes en local", s["H2"]))
    story.append(_table_simple([
        ["Componente", "Tecnología", "Despliegue"],
        ["Base de datos", "Postgres 17 + pg_trgm", "Docker Compose, puerto 5433"],
        ["Backend HTTP", "FastAPI + uvicorn (Python 3.14)", "alexa_server.py local"],
        ["Túnel a internet", "ngrok (subdominio reservado)", "8000 → URL pública HTTPS"],
        ["Skill / Lambda", "AWS Lambda Node.js 20", "Producción Alexa, en la nube"],
        ["Ingesta", "ingest.py asíncrono", "Ejecución manual, idempotente"],
    ], col_widths=[4 * cm, 5.5 * cm, 6.5 * cm]))

    story.append(Paragraph("El pipeline de ingesta", s["H2"]))
    story.append(Paragraph(
        "La ingesta puebla y mantiene la BD en tres fases asíncronas:",
        s["Body"]))
    story.append(_img(p_ing, 16))
    story.append(Paragraph(
        "Figura 2: pipeline de ingest.py. Las fases corren con concurrencia limitada (5 "
        "peticiones simultáneas) para no provocar rate limiting de Cookidoo.",
        s["Caption"]))

    story.append(Paragraph(
        "<b>Hallazgo destacable</b>: el endpoint público de búsqueda de Cookidoo "
        "(<code>cookidoo.es/search/es-ES</code>) devuelve JSON estructurado sin necesidad "
        "de login. Esto permite enumerar IDs de recetas rápidamente sin consumir cuota de "
        "la API autenticada. Para los detalles completos (ingredientes, pasos) sí hace falta "
        "login, gestionado por el SDK <code>cookidoo-api</code>.",
        s["Body"]))
    story.append(Paragraph(
        "El mercado regional &quot;Iberia&quot; de Cookidoo agrupa España y Portugal, por lo "
        "que ~20% de los resultados llegan en portugués. La fase 2 lee el campo "
        "<code>language</code> del JSON crudo y descarta los no-españoles. Para compensar "
        "se aplica <i>oversample</i> de 1.6× sobre el objetivo.",
        s["Body"]))
    story.append(PageBreak())

    # ── 4. Sistema de matching ────────────────────────────────────────────────
    story.append(Paragraph("4. Sistema de matching por ingredientes", s["H1"]))
    story.append(Paragraph(
        "Dada una lista de ingredientes del usuario, el sistema debe devolver las recetas "
        "que mejor encajan. La aproximación naive —solo coincidencias exactas— produce "
        "resultados pobres porque ignora relaciones semánticas (un usuario que tiene "
        "<b>pollo</b> debería ver recetas con <b>pollo de corral</b>, y posiblemente con "
        "<b>caldo de pollo</b> aunque con menor relevancia).",
        s["Body"]))

    story.append(Paragraph("Tiers de relación", s["H2"]))
    story.append(Paragraph(
        "La tabla <code>ingredient_edges</code> codifica relaciones entre lemmas. Cada "
        "relación se traduce en un peso al matchear:",
        s["Body"]))
    story.append(_img(p_tier, 14.5))
    story.append(Paragraph(
        "Figura 3: tres tiers de matching con pesos decrecientes. El SQL usa MAX(weight) "
        "agrupando por (recipe_id, qlemma) para que cada lemma del usuario cuente una sola "
        "vez por receta, al peso del tier más alto.",
        s["Caption"]))

    story.append(Paragraph("Tokenización greedy por n-gramas", s["H2"]))
    story.append(Paragraph(
        "El frontal de voz envía la frase entera del usuario (sin trocear) al backend, "
        "que aplica matching greedy probando n-gramas de longitud decreciente contra el "
        "catálogo de lemmas. Esto resuelve dos problemas a la vez: <b>compuestos "
        "multipalabra</b> (caldo de pollo, pimiento rojo) y <b>conjunciones omitidas</b> "
        "por el ASR de Alexa.",
        s["Body"]))
    story.append(_img(p_grd, 16))
    story.append(Paragraph(
        "Figura 4: traza del algoritmo sobre un ejemplo real. La palabra &quot;de&quot; no "
        "es stop word porque forma parte de compuestos preservados.",
        s["Caption"]))
    story.append(PageBreak())

    # ── 5. Capa de voz ────────────────────────────────────────────────────────
    story.append(Paragraph("5. Capa de voz: skill de Alexa", s["H1"]))
    story.append(Paragraph(
        "El diseño de la capa de voz pasó por tres iteraciones antes de llegar a una "
        "solución que cumpliera el requisito de no duplicar el catálogo de ingredientes "
        "fuera de la BD.",
        s["Body"]))
    story.append(_img(p_dec, 16))
    story.append(Paragraph(
        "Figura 5: las dos primeras opciones se descartaron por motivos distintos. La "
        "tercera mantiene la BD como única fuente de verdad.",
        s["Caption"]))

    story.append(Paragraph("Por qué AMAZON.SearchQuery", s["H2"]))
    story.append(Paragraph(
        "<code>AMAZON.SearchQuery</code> es un slot built-in de Alexa que captura texto "
        "libre arbitrario, sin vocabulario cerrado. La frase entera del usuario (&quot;tengo "
        "pollo garbanzos y pimiento rojo&quot;) llega al backend tal cual. Allí, el "
        "algoritmo greedy decide qué palabras son ingredientes consultando la BD.",
        s["Body"]))

    story.append(Paragraph(
        "<b>Limitación documentada</b>: <code>AMAZON.SearchQuery</code> requiere palabras "
        "portadoras (carrier words) antes del slot —<code>tengo {consulta}</code>, "
        "<code>recetas con {consulta}</code>—. No supone un problema en la práctica: una "
        "decena de utterances de muestra cubren las formas de hablar habituales.",
        s["Body"]))

    story.append(Paragraph("Detalles de implementación de la Lambda", s["H2"]))
    story.append(Paragraph(
        "La Lambda Node.js 20 usa <code>fetch</code> nativo con <code>AbortController</code> "
        "(timeout de 5 segundos) para llamar al backend. Distingue tres casos de respuesta "
        "y construye el SSML con prosodia ralentizada al 85% para nombres de receta largos. "
        "La cabecera <code>ngrok-skip-browser-warning: true</code> evita el interstitial "
        "HTML del plan free de ngrok durante el desarrollo (en producción AWS desaparece).",
        s["Body"]))
    story.append(PageBreak())

    # ── 6. Migración a AWS ────────────────────────────────────────────────────
    story.append(Paragraph("6. Migración a AWS: arquitectura objetivo", s["H1"]))
    story.append(Paragraph(
        "La configuración local sirve para desarrollo pero no para producción: la máquina "
        "del autor tiene que estar encendida, ngrok puede caerse, y no hay observabilidad "
        "ni tolerancia a fallos. La migración traslada cada componente al servicio "
        "gestionado equivalente de AWS.",
        s["Body"]))
    story.append(_img(p_aws, 16))
    story.append(Paragraph(
        "Figura 6: arquitectura objetivo. La Lambda backend corre el mismo FastAPI envuelto "
        "con Mangum como handler ASGI. RDS Proxy gestiona el pool de conexiones para "
        "absorber los cold starts.",
        s["Caption"]))

    story.append(Paragraph("Por qué cada elección", s["H2"]))
    story.append(_table_simple([
        ["Servicio", "Función", "Por qué"],
        ["RDS Postgres t4g.micro",
         "Catálogo de recetas",
         "Mismo motor que en local; t4g.micro es el escalón más barato con buen rendimiento."],
        ["Lambda + Mangum",
         "Backend HTTP",
         "Reutiliza el FastAPI sin cambios; pago por uso, free tier amplio."],
        ["API Gateway HTTP API",
         "Endpoint público",
         "Más barato que REST API y suficiente para POST/GET simples."],
        ["EventBridge cron",
         "Disparar ingesta diaria",
         "Sustituye al ejecutado manual; sin servidor que mantener."],
        ["Secrets Manager / SSM",
         "Credenciales y DSN",
         "Evita .env en disco; integración nativa con Lambda."],
        ["RDS Proxy",
         "Pool de conexiones",
         "Crítico con Lambda: protege RDS de connection storms en cold starts masivos."],
        ["CloudWatch Logs/Metrics",
         "Observabilidad",
         "Incluido por defecto; tracing y alertas sin infraestructura adicional."],
    ], col_widths=[3.5 * cm, 4 * cm, 9 * cm]))

    story.append(Paragraph("Coste estimado mensual", s["H2"]))
    story.append(_table_simple([
        ["Componente", "Coste"],
        ["RDS t4g.micro Single-AZ", "~13 €"],
        ["Lambda backend (free tier)", "0 €"],
        ["Lambda ingest 1×/día", "0 €"],
        ["API Gateway HTTP API <1M req/mes", "0 €"],
        ["NAT Gateway", "~32 €"],
        ["Secrets Manager (3 secretos)", "~1.20 €"],
        ["CloudWatch Logs (30 días)", "<1 €"],
        ["Total estimado", "~47 €/mes"],
    ], col_widths=[10 * cm, 4 * cm]))

    story.append(Paragraph(
        "<b>El NAT Gateway domina el coste.</b> Para reducirlo en el ámbito del TFG: dejar "
        "las Lambdas fuera de VPC, mantener RDS con <code>Publicly accessible = Yes</code> y "
        "restringir por Security Group + ranges de IP de Lambda en eu-west-1. Reduce el "
        "coste a ~15 €/mes a cambio de algo menos de elegancia arquitectónica.",
        s["Body"]))

    story.append(Paragraph("Orden de migración recomendado", s["H2"]))
    story.append(Paragraph(
        "1. Crear RDS y migrar el schema + datos (<code>pg_dump</code> / <code>pg_restore</code>).<br/>"
        "2. Desplegar el backend como Lambda + API Gateway con Mangum.<br/>"
        "3. Apuntar la Lambda de la skill al endpoint API Gateway, retirar ngrok.<br/>"
        "4. Meter las Lambdas en VPC, cerrar RDS al exterior.<br/>"
        "5. Mover secretos a SSM/Secrets Manager.<br/>"
        "6. Convertir <code>ingest.py</code> en Lambda programada con EventBridge.<br/>"
        "7. (Opcional) RDS Proxy y dominio personalizado vía Route 53 + ACM.",
        s["Body"]))
    story.append(PageBreak())

    # ── 7. Límites de la skill ────────────────────────────────────────────────
    story.append(Paragraph("7. Límites conocidos de la skill", s["H1"]))
    story.append(Paragraph(
        "Cualquier sistema conversacional opera dentro de un conjunto de restricciones "
        "técnicas y de producto que conviene documentar de cara a la entrega.",
        s["Body"]))

    story.append(Paragraph("Límites de Alexa y de la voz", s["H2"]))
    story.append(_table_simple([
        ["Límite", "Valor / consecuencia"],
        ["Tope de palabras por slot AMAZON.SearchQuery",
         "Variable; en la práctica frases <30 palabras"],
        ["Tope de respuesta hablada",
         "8000 caracteres SSML; hay que limitar lectura a top-3 recetas"],
        ["Timeout de respuesta de la skill",
         "8 segundos antes de que Alexa corte; el backend debe responder <5 s"],
        ["Conjunciones omitidas por ASR",
         "&quot;y&quot;/&quot;e&quot; a veces se transcriben como espacio (resuelto en backend)"],
        ["Reconocimiento de palabras fuera de catálogo",
         "El ASR puede transcribir mal: el fallback pg_trgm absorbe typos"],
        ["Slots únicos vs lista abierta",
         "AMAZON.SearchQuery solo uno por utterance; suficiente con frase libre"],
    ], col_widths=[6 * cm, 9 * cm]))

    story.append(Paragraph("Límites del backend y de la BD", s["H2"]))
    story.append(_table_simple([
        ["Límite", "Valor / consecuencia"],
        ["Cold start Lambda en VPC",
         "2-3 s la primera invocación; mitigable con provisioned concurrency"],
        ["Cobertura del catálogo",
         "Solo lo que ha pasado por ingest.py; ingredientes raros caen a not_found"],
        ["Rate limiting de Cookidoo en ingesta",
         "Concurrencia de 5 peticiones; ~3 min para 300 recetas"],
        ["Mercado Iberia mezcla idiomas",
         "Filtrado obligatorio por language=es en ingesta"],
        ["Idempotencia de ingest.py",
         "Sí (UPSERT); permite reanudar tras fallos sin duplicar"],
    ], col_widths=[6 * cm, 9 * cm]))

    story.append(Paragraph("Limitaciones del modelo NLU", s["H2"]))
    story.append(Paragraph(
        "El NLU de Alexa está entrenado para conversación general y, aunque "
        "<code>AMAZON.SearchQuery</code> captura texto libre, no entiende el dominio "
        "culinario por sí solo. Toda la inteligencia está en el backend: si un usuario "
        "dice &quot;tengo medio kilo de garbanzos y un poco de aceite&quot;, el sistema "
        "extrae <i>garbanzo</i> y <i>aceite</i> e ignora cantidades y modificadores. Esto "
        "funciona para búsqueda por tenencia, pero no resuelve consultas tipo &quot;quiero "
        "algo bajo en grasa&quot; o &quot;una receta para diabéticos&quot;: requeriría "
        "ampliar el modelo de datos con tags nutricionales.",
        s["Body"]))
    story.append(PageBreak())

    # ── 8. Permanencia de datos del usuario ───────────────────────────────────
    story.append(Paragraph(
        "8. Permanencia de datos del usuario: favoritos y preferencias", s["H1"]))
    story.append(Paragraph(
        "Una extensión natural del sistema actual es permitir al usuario guardar "
        "<b>recetas favoritas</b> entre sesiones (&quot;Alexa, guarda esta receta&quot;, "
        "&quot;¿qué tengo en mis favoritos?&quot;). Esto requiere persistencia ligada al "
        "<code>userId</code> que Alexa entrega en cada invocación.",
        s["Body"]))
    story.append(_img(p_fav, 16))
    story.append(Paragraph(
        "Figura 7: tres opciones de almacenamiento, con sus trade-offs.",
        s["Caption"]))

    story.append(Paragraph("Opciones evaluadas", s["H2"]))

    story.append(Paragraph("<b>Opción 1 — Persistent Attributes del SDK Alexa.</b>", s["H2"]))
    story.append(Paragraph(
        "El ASK SDK ofrece <code>attributesManager.getPersistentAttributes()</code> con "
        "un adapter de DynamoDB integrado. Crea automáticamente una tabla con clave "
        "<code>userId</code> y guarda un JSON arbitrario por usuario. Configuración: cuatro "
        "líneas en el constructor del SkillBuilder.",
        s["Body"]))
    story.append(Paragraph(
        "Ventajas: cero infraestructura adicional, el SDK gestiona serialización y caché, "
        "DynamoDB on-demand cuesta céntimos para volúmenes pequeños. Limitación: el JSON "
        "completo se lee y escribe entero en cada operación, así que no es óptimo si los "
        "favoritos crecieran a miles de entradas por usuario (irrelevante para el TFG).",
        s["Body"]))

    story.append(Paragraph("<b>Opción 2 — DynamoDB propia con esquema diseñado.</b>", s["H2"]))
    story.append(Paragraph(
        "Tabla con <code>partition_key=userId</code>, <code>sort_key=recipe_id</code>, "
        "más atributos auxiliares (fecha de guardado, etiqueta, valoración del usuario). "
        "Permite consultas tipo &quot;mis 10 favoritos más recientes&quot; con un GSI sobre "
        "fecha. Más control y mismo coste para volúmenes pequeños.",
        s["Body"]))
    story.append(Paragraph(
        "Es la opción recomendada si en el futuro se quieren funcionalidades sociales "
        "(recetas más guardadas globalmente, recomendación colaborativa).",
        s["Body"]))

    story.append(Paragraph(
        "<b>Opción 3 — Tabla en RDS con account linking contra Cookidoo.</b>",
        s["H2"]))
    story.append(Paragraph(
        "El usuario vincula su cuenta Cookidoo (OAuth account linking en la skill). El "
        "<code>userId</code> de Alexa se asocia al <code>cookidoo_user_id</code>, y los "
        "favoritos viven en una tabla relacional al lado del catálogo, con FKs limpias.",
        s["Body"]))
    story.append(Paragraph(
        "Ventaja: permite la funcionalidad realmente atractiva del TFG —añadir la receta "
        "elegida directamente a la cuenta Thermomix del usuario vía <code>cookidoo-api</code>—. "
        "Coste: account linking añade complejidad UX y obliga a Lambda en VPC para acceder "
        "a RDS.",
        s["Body"]))

    story.append(Paragraph("Recomendación", s["H2"]))
    story.append(Paragraph(
        "Para la entrega del TFG, <b>Opción 1 (Persistent Attributes)</b>: cumple el "
        "requisito funcional con esfuerzo mínimo y coste cero. Ofrece resultados "
        "demostrables en pocas horas.",
        s["Body"]))
    story.append(Paragraph(
        "Para el trabajo futuro, <b>migrar a la Opción 3</b> en cuanto se quiera la "
        "integración real con la cuenta Thermomix del usuario. Es la única que da sentido "
        "completo al producto: no solo &quot;te digo qué cocinar&quot;, sino &quot;te lo "
        "preparo en tu Thermomix con un comando de voz&quot;.",
        s["Body"]))
    story.append(PageBreak())

    # ── 9. Trabajo futuro ─────────────────────────────────────────────────────
    story.append(Paragraph("9. Trabajo futuro", s["H1"]))
    story.append(Paragraph(
        "Más allá de la migración a AWS y la persistencia de favoritos, hay varias líneas "
        "abiertas que el sistema actual habilita pero no cubre todavía:",
        s["Body"]))

    story.append(Paragraph("Diálogo multiturno y selección guiada", s["H2"]))
    story.append(Paragraph(
        "Hoy la skill devuelve el top-3 de recetas en una sola respuesta. Una mejora "
        "natural es un diálogo del tipo &quot;¿quieres más detalles de la primera, la "
        "segunda o la tercera?&quot;, con session attributes que mantengan la lista entre "
        "turnos. El SDK ya soporta este patrón mediante intents <code>NextIntent</code> y "
        "<code>SelectIntent</code> con dispatcher condicional.",
        s["Body"]))

    story.append(Paragraph("Account linking + add_recipe", s["H2"]))
    story.append(Paragraph(
        "El SDK <code>cookidoo-api</code> ya implementa la inserción de recetas en colecciones "
        "del usuario. Falta el flujo de OAuth de account linking en la skill (configurable "
        "desde el Developer Console) y el almacenamiento del refresh token cifrado por "
        "<code>userId</code>. Una vez resuelto, la skill cierra el ciclo completo: voz → "
        "matching → selección → inserción en la cuenta Thermomix.",
        s["Body"]))

    story.append(Paragraph("Catálogo más amplio y mantenimiento incremental", s["H2"]))
    story.append(Paragraph(
        "El catálogo actual (300 recetas) cubre la prueba de concepto pero no la realidad "
        "de Cookidoo (decenas de miles). El siguiente paso es ampliar progresivamente y "
        "añadir descubrimiento incremental por <code>publishedAt</code>: cada noche, la "
        "Lambda <code>ingest</code> trae solo las recetas publicadas en las últimas 48 h.",
        s["Body"]))

    story.append(Paragraph("Búsqueda enriquecida", s["H2"]))
    story.append(Paragraph(
        "El esquema <code>raw_json</code> ya almacena tags, dificultad, tiempo total y "
        "categorías. Sin tocar la ingesta se pueden añadir filtros conversacionales: "
        "&quot;recetas rápidas con pollo&quot; (filtro por <code>totalTime &lt; 30 min</code>), "
        "&quot;postre con manzana&quot; (filtro por categoría). El backend solo necesita "
        "exponer parámetros de query adicionales en <code>/match-text</code>.",
        s["Body"]))
    story.append(PageBreak())

    # ── 10. Conclusiones ──────────────────────────────────────────────────────
    story.append(Paragraph("10. Conclusiones", s["H1"]))
    story.append(Paragraph(
        "El sistema implementa, en su versión actual, un asistente de voz funcional que "
        "transforma una consulta hablada (&quot;tengo pollo, garbanzos y pimiento&quot;) en una "
        "lista rankeada de recetas oficiales de Cookidoo, en menos de 200 milisegundos de "
        "tiempo de procesamiento. La arquitectura mantiene una separación estricta de "
        "responsabilidades: Alexa hace ASR e identifica el intent, la Lambda orquesta la "
        "conversación, y el backend concentra toda la lógica de dominio.",
        s["Body"]))
    story.append(Paragraph(
        "La decisión de no duplicar el catálogo de ingredientes fuera de la base de datos "
        "—descartando tanto el hardcoding en el slot type como el split en la Lambda— marca "
        "el carácter del proyecto. El sistema queda <b>autocontenido y mantenible</b>: una "
        "única tabla actualizable como fuente de verdad, sin sincronizaciones manuales con "
        "el modelo de Alexa.",
        s["Body"]))
    story.append(Paragraph(
        "El plan de migración a AWS es el siguiente hito y está descrito en detalle en "
        "<code>migracion.md</code>. La transición se ha diseñado para ser <b>incremental</b>: "
        "cada paso deja una versión del sistema funcional, lo que permite detectar "
        "problemas de configuración (red, IAM, secretos) en escenarios acotados antes de "
        "introducir el siguiente componente.",
        s["Body"]))
    story.append(Paragraph(
        "Como reflexión técnica final: el patrón de <i>poner la inteligencia del dominio en "
        "el backend y dejar la interfaz conversacional lo más fina posible</i> es trasladable "
        "a cualquier integración de voz futura. Si mañana se añade un canal Telegram, una "
        "skill de Google Assistant o una webapp, todos consumen el mismo "
        "<code>/match-text</code> sin necesidad de duplicar nada.",
        s["Body"]))

    doc.build(story, onFirstPage=_portada, onLaterPages=_on_page)

    for f in (p_arq, p_ing, p_tier, p_dec, p_grd, p_aws, p_fav):
        try:
            os.unlink(f)
        except OSError:
            pass
    try:
        tmpdir.rmdir()
    except OSError:
        pass


if __name__ == "__main__":
    out = Path(__file__).parent / "Documentacion_TFG_Thermomix.pdf"
    build_pdf(out)
    print(f"PDF generado: {out}")
    print(f"Tamaño: {out.stat().st_size / 1024:.1f} KB")
