"""
Genera dos diagramas de flujo del TFG Thermomix-Alexa con colores pastel,
texto con borde negro y flechas que solo tocan los bordes de las formas.
  - img_explicativas/flujo_vertical.jpeg
  - img_explicativas/flujo_horizontal.jpeg
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import matplotlib.patheffects as pe

os.chdir(r'D:\TRABAJO_FIN_GRADO_THERMOMIX')

# ── Paleta pastel ─────────────────────────────────────────────────────────────
C_START = '#6DBF82'   # verde pastel
C_PROC  = '#5DA8C8'   # azul pastel
C_DEC   = '#F0A04B'   # naranja pastel
C_ERR   = '#D96B6B'   # rojo pastel
C_ARR   = '#3A3A3A'   # flechas
C_EDGE  = '#666666'   # borde formas


# ── Primitivas ────────────────────────────────────────────────────────────────

def txt(ax, x, y, text, fs=8.5):
    t = ax.text(x, y, text, ha='center', va='center', fontsize=fs,
                color='white', fontweight='bold', zorder=5,
                multialignment='center', linespacing=1.4)
    t.set_path_effects([pe.withStroke(linewidth=1.3, foreground='black')])


def rect(ax, cx, cy, w, h, text, color, fs=8.5):
    ax.add_patch(FancyBboxPatch(
        (cx - w/2, cy - h/2), w, h,
        boxstyle='round,pad=0.15',
        fc=color, ec=C_EDGE, lw=1.6, zorder=3))
    txt(ax, cx, cy, text, fs)
    return {
        'T': (cx,       cy + h/2),
        'B': (cx,       cy - h/2),
        'L': (cx - w/2, cy),
        'R': (cx + w/2, cy),
    }


def diamond(ax, cx, cy, w, h, text, fs=8.5):
    ax.add_patch(plt.Polygon(
        [(cx, cy+h/2), (cx+w/2, cy), (cx, cy-h/2), (cx-w/2, cy)],
        fc=C_DEC, ec=C_EDGE, lw=1.6, zorder=3))
    txt(ax, cx, cy, text, fs)
    return {
        'T': (cx,       cy + h/2),
        'B': (cx,       cy - h/2),
        'L': (cx - w/2, cy),
        'R': (cx + w/2, cy),
    }


def _annotate(ax, p1, p2, with_arrow):
    style = '->' if with_arrow else '-'
    ax.annotate('', xy=p2, xytext=p1,
                arrowprops=dict(arrowstyle=style, color=C_ARR, lw=1.9,
                                connectionstyle='arc3,rad=0',
                                shrinkA=0, shrinkB=0))


def _label(ax, x, y, text):
    ax.text(x, y, text, ha='center', va='center', fontsize=8.5,
            color='#111111', fontweight='bold',
            bbox=dict(fc='white', ec='none', alpha=0.93, pad=1.5))


def arr(ax, p1, p2, label='', lo=(0, 0)):
    """Flecha recta de borde a borde."""
    _annotate(ax, p1, p2, True)
    if label:
        _label(ax, (p1[0]+p2[0])/2+lo[0], (p1[1]+p2[1])/2+lo[1], label)


def arr_elbow(ax, p1, p2, label='', lo=(0, 0), corner='v'):
    """
    Flecha en L. corner='v': tramo vertical primero, luego horizontal.
                  corner='h': tramo horizontal primero, luego vertical.
    La etiqueta se coloca cerca de p1 + lo.
    """
    x1, y1 = p1
    x2, y2 = p2
    mid = (x1, y2) if corner == 'v' else (x2, y1)
    _annotate(ax, p1, mid, False)   # primer tramo sin flecha
    _annotate(ax, mid, p2, True)    # segundo tramo con flecha
    if label:
        _label(ax, x1 + lo[0], y1 + lo[1], label)


def legend_row(ax, W, cy, items, fs=8):
    gap = W / (len(items) + 1)
    for i, (c, lbl) in enumerate(items):
        cx = gap * (i + 1)
        ax.add_patch(FancyBboxPatch((cx-1.3, cy-0.32), 2.6, 0.64,
                                    boxstyle='round,pad=0.1',
                                    fc=c, ec=C_EDGE, lw=1, zorder=3))
        t = ax.text(cx, cy, lbl, ha='center', va='center',
                    fontsize=fs, color='white', fontweight='bold', zorder=4)
        t.set_path_effects([pe.withStroke(linewidth=0.8, foreground='black')])


LEGEND = [(C_START, 'Inicio / Fin OK'), (C_PROC, 'Proceso'),
          (C_DEC, 'Decisión'), (C_ERR, 'Error / Fallback')]


# ═══════════════════════════════════════════════════════════════════════════════
#  DIAGRAMA VERTICAL
# ═══════════════════════════════════════════════════════════════════════════════

def make_vertical():
    W, H = 18, 30
    fig, ax = plt.subplots(figsize=(W * 0.58, H * 0.58))
    ax.set_xlim(0, W); ax.set_ylim(0, H)
    ax.axis('off'); fig.patch.set_facecolor('white')

    # Ejes
    X  = 9.0    # eje principal
    XL = 2.4    # columna izq – fallbacks
    XR = 15.2   # columna der – rama 1 receta

    RW, RH = 4.8, 0.88
    DW, DH = 4.2, 1.22
    EW, EH = 3.6, 0.88

    # ── Posiciones Y ──────────────────────────────────────────────────────────
    Y = {
        'ini':  28.6,
        'd1':   27.0,
        'p1':   25.4,
        'p2':   24.1,
        'd2':   22.5,
        'p3':   20.9,
        'd3':   19.3,
        'd4':   17.5,
        'p4':   15.8,
        'p5':   14.1,
        'd5':   12.4,
        'p6':   10.7,
        'd6':    9.0,
        'ok':    7.2,
        # Ramas derechas
        'p4r':  17.5,   # "¿La guardo?" – mismo Y que d4
        'usno': 15.8,   # "De acuerdo, no guardo" – mismo Y que p4
        'erno':  9.0,   # error guardado – mismo Y que d6
    }

    # ── Nodos ─────────────────────────────────────────────────────────────────
    s    = rect(ax,  X,   Y['ini'], RW, RH, "USUARIO HABLA A ALEXA",                C_START, fs=9.5)
    d1   = diamond(ax, X, Y['d1'], DW, DH, "¿Intent\nreconocido?")
    p1   = rect(ax,  X,   Y['p1'], RW, RH, "Lambda lee slot `consulta`\n(AMAZON.SearchQuery)", C_PROC)
    p2   = rect(ax,  X,   Y['p2'], RW, RH, "POST /match-text  →  Backend FastAPI",  C_PROC)
    d2   = diamond(ax, X, Y['d2'], DW, DH, "¿Ingredientes\nreconocidos?")
    p3   = rect(ax,  X,   Y['p3'], RW, RH, "match_engine.py\nBusca recetas en PostgreSQL", C_PROC)
    d3   = diamond(ax, X, Y['d3'], DW, DH, "¿Recetas\nencontradas?")
    d4   = diamond(ax, X, Y['d4'], DW, DH, "¿Más de 1 receta\ncon score máximo?")
    p4   = rect(ax,  X,   Y['p4'], RW, RH, "Alexa lee las N mejores recetas\ny pregunta cuál guardar", C_PROC)
    p5   = rect(ax,  X,   Y['p5'], RW, RH, "Usuario responde\n(ordinal: primera / segunda…)", C_PROC)
    d5   = diamond(ax, X, Y['d5'], DW, DH, "¿Sesión Alexa\naún activa?")
    p6   = rect(ax,  X,   Y['p6'], RW, RH, "POST /save\n{recipe_id: 'rXXXXXX'}",    C_PROC)
    d6   = diamond(ax, X, Y['d6'], DW, DH, "¿Guardado\nexitoso?")
    ok   = rect(ax,  X,   Y['ok'], RW, EH, "Alexa: 'He guardado [receta]\nen tu colección'", C_START)

    # Rama derecha: 1 sola receta
    p4r  = rect(ax,  XR,  Y['p4r'],  EW, EH, "Alexa: '¿Guardas\n[nombre]?'",       C_PROC)
    usno = rect(ax,  XR,  Y['usno'], EW, EH, "Alexa: 'De acuerdo,\nno guardo nada'", C_ERR)
    erno = rect(ax,  XR,  Y['erno'], EW, EH, "Alexa: 'No pude guardar\n[error]'",   C_ERR)

    # Fallbacks izquierda
    fb1  = rect(ax,  XL,  Y['d1'], EW, EH, "Alexa: 'No te entendí'\n(FallbackIntent)", C_ERR)
    fb2  = rect(ax,  XL,  Y['d2'], EW, EH, "Alexa: 'No reconocí\nlos ingredientes'",   C_ERR)
    fb3  = rect(ax,  XL,  Y['d3'], EW, EH, "Alexa: 'No hay recetas\ncon esos ingred.'", C_ERR)
    fb5  = rect(ax,  XL,  Y['d5'], EW, EH, "Alexa: 'Dime primero\nqué ingredientes'",  C_ERR)

    # ── Flechas eje principal ─────────────────────────────────────────────────
    arr(ax, s['B'],  d1['T'])
    arr(ax, d1['B'], p1['T'],  'SÍ', (0.42, 0))
    arr(ax, p1['B'], p2['T'])
    arr(ax, p2['B'], d2['T'])
    arr(ax, d2['B'], p3['T'],  'SÍ', (0.42, 0))
    arr(ax, p3['B'], d3['T'])
    arr(ax, d3['B'], d4['T'],  'SÍ', (0.42, 0))
    arr(ax, d4['B'], p4['T'],  'SÍ', (0.42, 0))   # más de 1 receta: baja
    arr(ax, p4['B'], p5['T'])
    arr(ax, p5['B'], d5['T'])
    arr(ax, d5['B'], p6['T'],  'SÍ', (0.42, 0))
    arr(ax, p6['B'], d6['T'])
    arr(ax, d6['B'], ok['T'],  'SÍ', (0.42, 0))

    # D4 NO → p4r (horizontal, mismo Y)
    arr(ax, d4['R'], p4r['L'], 'NO\n(1 receta)', (1.05, 0.3))

    # p4r SÍ → p5 (elbow: baja de p4r a Y['p5'], luego izquierda)
    arr_elbow(ax, p4r['B'], p5['R'], 'SÍ', (0.5, -0.32), corner='v')

    # p4r NO → usno (vertical, mismo X)
    arr(ax, p4r['B'], usno['T'], 'NO', (0.42, 0))

    # D6 NO → erno (horizontal, mismo Y)
    arr(ax, d6['R'], erno['L'], 'NO', (0.9, 0.3))

    # ── Fallbacks (todos horizontal mismo Y) ─────────────────────────────────
    arr(ax, d1['L'], fb1['R'], 'NO', (-0.9, 0.3))
    arr(ax, d2['L'], fb2['R'], 'NO', (-0.9, 0.3))
    arr(ax, d3['L'], fb3['R'], 'NO', (-0.9, 0.3))
    arr(ax, d5['L'], fb5['R'], 'NO', (-0.9, 0.3))

    # ── Título y leyenda ──────────────────────────────────────────────────────
    ax.text(W/2, 29.5, "Flujo TFG Thermomix / Alexa  —  Vertical",
            ha='center', va='center', fontsize=11.5, fontweight='bold', color='#222222')
    legend_row(ax, W, 0.9, LEGEND)

    plt.tight_layout(pad=0.3)
    plt.savefig('img_explicativas/flujo_vertical.jpeg',
                dpi=150, format='jpeg', bbox_inches='tight', facecolor='white')
    plt.close()
    print("OK flujo_vertical.jpeg")


# ═══════════════════════════════════════════════════════════════════════════════
#  DIAGRAMA HORIZONTAL  (snake: fila 1 →  /  fila 2 ←)
# ═══════════════════════════════════════════════════════════════════════════════

def make_horizontal():
    W, H = 34, 16
    fig, ax = plt.subplots(figsize=(W * 0.55, H * 0.55))
    ax.set_xlim(0, W); ax.set_ylim(0, H)
    ax.axis('off'); fig.patch.set_facecolor('white')

    RW, RH = 3.9, 0.85
    DW, DH = 3.5, 1.18
    EW, EH = 3.5, 0.85

    Y1 = 10.8   # fila 1 (→)
    Y2 =  5.8   # fila 2 (←)
    YT = 13.4   # fallbacks arriba
    YB =  3.0   # fallbacks abajo

    # Columnas para 7 nodos (mismo X compartido entre filas)
    XS = [2.0, 6.8, 11.6, 16.4, 21.2, 26.0, 30.8]

    # ── Fila 1 (→) ────────────────────────────────────────────────────────────
    s  = rect(ax,    XS[0], Y1, RW, RH, "USUARIO\nHABLA A ALEXA",             C_START, fs=8.5)
    d1 = diamond(ax, XS[1], Y1, DW, DH, "¿Intent\nreconocido?")
    p1 = rect(ax,    XS[2], Y1, RW, RH, "Lambda lee slot\n`consulta`",         C_PROC)
    p2 = rect(ax,    XS[3], Y1, RW, RH, "POST /match-text\n→ Backend",         C_PROC)
    d2 = diamond(ax, XS[4], Y1, DW, DH, "¿Ingredientes\nreconocidos?")
    p3 = rect(ax,    XS[5], Y1, RW, RH, "match_engine.py\nBusca en PostgreSQL", C_PROC)
    d3 = diamond(ax, XS[6], Y1, DW, DH, "¿Recetas\nencontradas?")

    # ── Fila 2 (←, mismas X en orden inverso) ────────────────────────────────
    d4 = diamond(ax, XS[6], Y2, DW, DH, "¿Más de 1\nreceta?")
    p4 = rect(ax,    XS[5], Y2, RW, RH, "Alexa lee N recetas\ny pregunta cuál", C_PROC)
    p5 = rect(ax,    XS[4], Y2, RW, RH, "Usuario elige\n(ordinal)",             C_PROC)
    d5 = diamond(ax, XS[3], Y2, DW, DH, "¿Sesión\nactiva?")
    p6 = rect(ax,    XS[2], Y2, RW, RH, "POST /save\n{recipe_id}",              C_PROC)
    d6 = diamond(ax, XS[1], Y2, DW, DH, "¿Guardado\nexitoso?")
    ok = rect(ax,    XS[0], Y2, RW, RH, "Alexa: 'He guardado\n[receta]'",      C_START)

    # ── Fallbacks arriba (NO de fila 1) ──────────────────────────────────────
    fb1 = rect(ax, XS[1], YT, EW, EH, "Alexa: 'No te entendí'\n(FallbackIntent)", C_ERR)
    fb2 = rect(ax, XS[4], YT, EW, EH, "Alexa: 'No reconocí\nlos ingredientes'",   C_ERR)
    fb3 = rect(ax, XS[6], YT, EW, EH, "Alexa: 'No hay recetas\ncon esos ingred.'", C_ERR)

    # ── Fallbacks abajo (NO de fila 2) ───────────────────────────────────────
    p4r = rect(ax, XS[6], YB, EW, EH, "Alexa: '¿Guardas\n[nombre]?'\n(1 receta)", C_PROC)
    fb5 = rect(ax, XS[3], YB, EW, EH, "Alexa: 'Dime primero\nqué ingredientes'",  C_ERR)
    erno= rect(ax, XS[1], YB, EW, EH, "Alexa: 'No pude guardar\n[error]'",        C_ERR)

    # ── Flechas fila 1 (→) ───────────────────────────────────────────────────
    arr(ax, s['R'],  d1['L'])
    arr(ax, d1['R'], p1['L'],  'SÍ', (0, -0.32))
    arr(ax, p1['R'], p2['L'])
    arr(ax, p2['R'], d2['L'])
    arr(ax, d2['R'], p3['L'],  'SÍ', (0, -0.32))
    arr(ax, p3['R'], d3['L'])

    # Snake: D3 SÍ baja a D4 (mismo X = XS[6])
    arr(ax, d3['B'], d4['T'],  'SÍ', (0.42, 0))

    # ── Flechas fila 2 (←) ───────────────────────────────────────────────────
    arr(ax, d4['L'], p4['R'],  'SÍ', (0, 0.32))
    arr(ax, p4['L'], p5['R'])
    arr(ax, p5['L'], d5['R'])
    arr(ax, d5['L'], p6['R'],  'SÍ', (0, 0.32))
    arr(ax, p6['L'], d6['R'])
    arr(ax, d6['L'], ok['R'],  'SÍ', (0, 0.32))

    # ── Fallbacks arriba (vertical mismo X) ──────────────────────────────────
    arr(ax, d1['T'], fb1['B'], 'NO', (0.42, 0))
    arr(ax, d2['T'], fb2['B'], 'NO', (0.42, 0))
    arr(ax, d3['T'], fb3['B'], 'NO', (0.42, 0))

    # ── Fallbacks abajo (vertical mismo X) ───────────────────────────────────
    arr(ax, d4['B'], p4r['T'], 'NO\n(1 receta)', (0.5, 0))
    arr(ax, d5['B'], fb5['T'], 'NO', (0.42, 0))
    arr(ax, d6['B'], erno['T'],'NO', (0.42, 0))

    # P4r SÍ → P5: elbow (sube de p4r, luego izquierda hasta p5['R'])
    arr_elbow(ax, p4r['T'], p5['B'], 'SÍ', (-0.5, 0.32), corner='v')

    # ── Título y leyenda ──────────────────────────────────────────────────────
    ax.text(W/2, 15.0, "Flujo TFG Thermomix / Alexa  —  Horizontal",
            ha='center', va='center', fontsize=12, fontweight='bold', color='#222222')
    legend_row(ax, W, 0.9, LEGEND)

    plt.tight_layout(pad=0.3)
    plt.savefig('img_explicativas/flujo_horizontal.jpeg',
                dpi=150, format='jpeg', bbox_inches='tight', facecolor='white')
    plt.close()
    print("OK flujo_horizontal.jpeg")


if __name__ == '__main__':
    make_vertical()
    make_horizontal()
    print("Listo - imagenes en img_explicativas/")
