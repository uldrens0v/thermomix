"""Genera el diagrama de flujo del proyecto TFG Thermomix-Alexa."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import matplotlib.patheffects as pe

# ── Figura ────────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(18, 28))
ax.set_xlim(0, 18)
ax.set_ylim(0, 28)
ax.axis('off')
fig.patch.set_facecolor('white')
ax.set_facecolor('white')

# ── Paleta ────────────────────────────────────────────────────────────────────
C_START = '#27AE60'   # verde  – inicio / fin OK
C_PROC  = '#2980B9'   # azul   – proceso
C_DEC   = '#E67E22'   # naranja– decisión
C_ERR   = '#E74C3C'   # rojo   – fallback / error
C_ARR   = '#2C3E50'   # gris oscuro – flechas

# ── Helpers ───────────────────────────────────────────────────────────────────
def rect(cx, cy, w, h, text, color, fs=8.5):
    p = FancyBboxPatch((cx - w/2, cy - h/2), w, h,
                       boxstyle="round,pad=0.18",
                       fc=color, ec='white', lw=2.5, zorder=3)
    ax.add_patch(p)
    ax.text(cx, cy, text, ha='center', va='center', fontsize=fs,
            color='white', fontweight='bold', zorder=4,
            multialignment='center', linespacing=1.45)


def diamond(cx, cy, w, h, text, fs=8.5):
    xs = [cx, cx + w/2, cx, cx - w/2]
    ys = [cy + h/2, cy, cy - h/2, cy]
    p = plt.Polygon(list(zip(xs, ys)),
                    fc=C_DEC, ec='white', lw=2.5, zorder=3)
    ax.add_patch(p)
    ax.text(cx, cy, text, ha='center', va='center', fontsize=fs,
            color='white', fontweight='bold', zorder=4,
            multialignment='center', linespacing=1.45)


def arrow(x1, y1, x2, y2, label='', lo=(0, 0)):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=C_ARR, lw=2.2,
                                connectionstyle='arc3,rad=0'))
    if label:
        mx, my = (x1 + x2) / 2 + lo[0], (y1 + y2) / 2 + lo[1]
        ax.text(mx, my, label, ha='center', va='center', fontsize=8.5,
                color=C_ARR, fontweight='bold',
                bbox=dict(fc='white', ec='none', alpha=0.92, pad=2))


def elbow(x1, y1, xm, y2, label='', lo=(0, 0)):
    """Flecha en L: baja de (x1,y1) a (x1,xm_y) luego va a (xm, y2)."""
    # Tramo vertical
    ax.annotate('', xy=(xm, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=C_ARR, lw=2.2,
                                connectionstyle='angle,angleA=90,angleB=0'))
    if label:
        lx, ly = x1 + lo[0], y1 + lo[1]
        ax.text(lx, ly, label, ha='center', va='center', fontsize=8.5,
                color=C_ARR, fontweight='bold',
                bbox=dict(fc='white', ec='none', alpha=0.92, pad=2))


# ── Coordenadas ───────────────────────────────────────────────────────────────
X  = 9.0   # eje principal
XL = 2.8   # columna izquierda (fallbacks NO)
XR = 14.8  # columna derecha (rama 1 receta / error guardado)

RW = 4.8   # ancho rect principal
RH = 0.95  # alto rect
DW = 4.2   # ancho rombo
DH = 1.3   # alto rombo
ERW = 3.8  # ancho rect error
ERH = 0.95

y_ini  = 26.8
y_d1   = 25.1   # ¿Intent reconocido?
y_p1   = 23.4   # Lambda lee slot
y_p2   = 22.1   # POST /match-text
y_d2   = 20.4   # ¿Ingredientes reconocidos?
y_p3   = 18.7   # BD busca recetas
y_d3   = 17.0   # ¿Recetas encontradas?
y_d4   = 15.1   # ¿Más de 1 receta?
y_p4   = 13.4   # Alexa presenta recetas
y_p4r  = 15.1   # "¿La guardo?" (1 receta, derecha)
y_p5   = 11.7   # Usuario elige / responde
y_d5   = 10.0   # ¿Sesión activa?
y_p6   = 8.3    # POST /save
y_d6   = 6.6    # ¿Guardado exitoso?
y_ok   = 5.0    # Fin OK
y_enok = 5.0    # Fin error guardado (derecha)
y_uNo  = 13.4   # Usuario dice NO a "¿la guardo?"

# ── Nodos ─────────────────────────────────────────────────────────────────────
rect(X,  y_ini, RW, RH, "USUARIO HABLA A ALEXA", C_START, fs=10)

diamond(X, y_d1, DW, DH, "¿Intent\nreconocido?")
rect(X,  y_p1,  RW, RH, "Lambda lee slot `consulta`\n(AMAZON.SearchQuery)", C_PROC)
rect(X,  y_p2,  RW, RH, "POST /match-text → Backend FastAPI", C_PROC)
diamond(X, y_d2, DW, DH, "¿Ingredientes\nreconocidos?")
rect(X,  y_p3,  RW, RH, "match_engine.py\nBusca recetas en PostgreSQL", C_PROC)
diamond(X, y_d3, DW, DH, "¿Recetas\nencontradas?")
diamond(X, y_d4, DW, DH, "¿Más de 1 receta\ncon score máximo?")

# Rama SÍ (varias recetas) – centrada
rect(X,  y_p4,  RW, RH,
     "Alexa lee las N mejores recetas\ny pregunta cuál guardar", C_PROC)

# Rama NO (1 sola receta) – derecha
rect(XR, y_p4r, ERW, ERH, "Alexa: '¿Guardas\n[nombre]?'", C_PROC)
rect(XR, y_uNo, ERW, ERH,
     "Alexa: 'De acuerdo,\nno guardo nada'", C_ERR)

rect(X,  y_p5,  RW, RH,
     "Usuario responde\n(ordinal: primera / segunda…)", C_PROC)

diamond(X, y_d5, DW, DH, "¿Sesión Alexa\naún activa?")
rect(X,  y_p6,  RW, RH, "POST /save\n{recipe_id: 'rXXXXXX'}", C_PROC)
diamond(X, y_d6, DW, DH, "¿Guardado\nexitoso?")

rect(X - 1.5, y_ok,  3.8, ERH,
     "Alexa: 'He guardado\n[receta] en tu colección'", C_START)
rect(XR,      y_enok, ERW, ERH,
     "Alexa: 'No pude guardar\n[error Cookidoo]'", C_ERR)

# ── Fallbacks izquierda ────────────────────────────────────────────────────────
rect(XL, y_d1, ERW, ERH, "Alexa: 'No te entendí'\n(FallbackIntent)", C_ERR)
rect(XL, y_d2, ERW, ERH, "Alexa: 'No reconocí\nlos ingredientes'",   C_ERR)
rect(XL, y_d3, ERW, ERH, "Alexa: 'No hay recetas\ncon esos ingredientes'", C_ERR)
rect(XL, y_d5, ERW, ERH, "Alexa: 'Dime primero\nqué ingredientes tienes'", C_ERR)

# ── Flechas – eje principal ───────────────────────────────────────────────────
arrow(X, y_ini - RH/2,   X, y_d1 + DH/2)
arrow(X, y_d1  - DH/2,   X, y_p1 + RH/2,  label='SÍ', lo=(0.45, 0))
arrow(X, y_p1  - RH/2,   X, y_p2 + RH/2)
arrow(X, y_p2  - RH/2,   X, y_d2 + DH/2)
arrow(X, y_d2  - DH/2,   X, y_p3 + RH/2,  label='SÍ', lo=(0.45, 0))
arrow(X, y_p3  - RH/2,   X, y_d3 + DH/2)
arrow(X, y_d3  - DH/2,   X, y_d4 + DH/2,  label='SÍ', lo=(0.45, 0))

# D4 → SÍ (varias recetas) – baja al centro
arrow(X - DW/4, y_d4 - DH/4, X, y_p4 + RH/2, label='SÍ', lo=(-0.6, 0.15))

# D4 → NO (1 receta) – va a la derecha
elbow(X + DW/2, y_d4, XR, y_p4r + RH/2, label='NO\n(1 receta)', lo=(1.0, 0.2))

# "¿La guardo?" → SÍ → converge en P5
elbow(XR, y_p4r - ERH/2, X + RW/2, y_p5, label='SÍ', lo=(0.5, -0.4))

# "¿La guardo?" → NO → "De acuerdo"
arrow(XR, y_p4r - ERH/2, XR, y_uNo + ERH/2, label='NO', lo=(0.45, 0))

# P4 → P5
arrow(X, y_p4 - RH/2, X, y_p5 + RH/2)

# P5 → D5
arrow(X, y_p5 - RH/2, X, y_d5 + DH/2)

# D5 → SÍ → P6
arrow(X, y_d5 - DH/2, X, y_p6 + RH/2, label='SÍ', lo=(0.45, 0))

# P6 → D6
arrow(X, y_p6 - RH/2, X, y_d6 + DH/2)

# D6 → SÍ → END OK
arrow(X - DW/4, y_d6 - DH/4, X - 1.5, y_ok + ERH/2, label='SÍ', lo=(-0.5, 0.15))

# D6 → NO → error guardado
elbow(X + DW/2, y_d6, XR, y_enok + ERH/2, label='NO', lo=(0.8, 0.2))

# ── Flechas – fallbacks izquierda (NO desde rombo) ────────────────────────────
elbow(X - DW/2, y_d1, XL, y_d1, label='NO', lo=(-0.7, 0.3))
elbow(X - DW/2, y_d2, XL, y_d2, label='NO', lo=(-0.7, 0.3))
elbow(X - DW/2, y_d3, XL, y_d3, label='NO', lo=(-0.7, 0.3))
elbow(X - DW/2, y_d5, XL, y_d5, label='NO', lo=(-0.7, 0.3))

# ── Título ────────────────────────────────────────────────────────────────────
ax.text(9, 27.6, "Flujo completo — TFG Thermomix / Alexa",
        ha='center', va='center', fontsize=13, fontweight='bold',
        color='#2C3E50')

# ── Leyenda ───────────────────────────────────────────────────────────────────
legend_y = 1.5
for x_leg, color, label in [
    (3.0, C_START, 'Inicio / Fin exitoso'),
    (6.5, C_PROC,  'Proceso / Paso'),
    (10.0, C_DEC,  'Decisión'),
    (13.5, C_ERR,  'Error / Fallback'),
]:
    p = FancyBboxPatch((x_leg - 1.1, legend_y - 0.3), 2.2, 0.6,
                       boxstyle="round,pad=0.1",
                       fc=color, ec='white', lw=1.5, zorder=3)
    ax.add_patch(p)
    ax.text(x_leg, legend_y, label, ha='center', va='center',
            fontsize=8, color='white', fontweight='bold', zorder=4)

ax.text(9, 0.6, "Leyenda", ha='center', va='center',
        fontsize=9, color='#2C3E50', fontweight='bold')

# ── Guardar ───────────────────────────────────────────────────────────────────
plt.tight_layout(pad=0.3)
plt.savefig('flujo_tfg_thermomix.jpeg', dpi=150, format='jpeg',
            bbox_inches='tight', facecolor='white')
print("Imagen guardada: flujo_tfg_thermomix.jpeg")
