"""Normalizador determinista de nombres de ingredientes Cookidoo.

Objetivo: mapear strings crudos (ej. "de dientes de ajo picados") a un lemma
canonico (ej. "ajo") que la Lambda de Alexa usa para la busqueda por ingrediente.

Diseno:
  1. preclean          lower, sin tildes, sin parentesis, corta por coma
  2. token_aliases     regionalismos word-level (palta->aguacate, papa->patata)
  3. leading_quant     quita cuantificadores frontales (dientes de, ramita de)
  4. leading_fillers   quita "de/del/con/sin/para" al inicio
  5. singularize       plural->singular en cada palabra
  6. compound_prefix   si empieza con un compuesto conocido, devuelve ese
  7. cut_prefix        quita cortes de carne (pechuga de, filete de, carne de)
  8. trailing_mods     quita adjetivos de preparacion (picado, rallado, molido)
  9. compound_prefix   re-chequeo tras quitar modificadores
 10. cleanup           whitespace final

La lista de compuestos preservados (COMPOUND_PRESERVE) es deliberadamente
explicita: un LLM decidiria distinto en cada run. Aqui, tu controlas que
"aceite de oliva" se conserve y "pechuga de pollo" se colapse a "pollo".
"""
from __future__ import annotations

import re
import unicodedata


# ── Regionalismos LatAm -> ES (word-level, antes de todo) ────────────────────
# Solo palabras univocas que nunca cambian de significado en contexto de comida.
TOKEN_ALIASES: dict[str, str] = {
    "palta": "aguacate",
    "papa": "patata",
    "papas": "patatas",
    "jitomate": "tomate",
    "jitomates": "tomates",
    "soya": "soja",
    "ajonjoli": "sesamo",
    "repollo": "col",
    "cambray": "cebolleta",
    "durazno": "melocoton",
    "frijol": "judia",
    "frijoles": "judias",
    "elote": "maiz",
    "platano": "platano",  # no-op, evita dudas
    "jugo": "zumo",       # LatAm -> ES
    "res": "ternera",     # LatAm -> ES
}

# ── Compuestos preservados (el lemma es el compuesto, no su cabeza) ──────────
# Orden irrelevante: matcheamos por longitud descendente al aplicar.
COMPOUND_PRESERVE: set[str] = {
    # aceites
    "aceite de oliva", "aceite de girasol", "aceite de sesamo",
    "aceite de coco", "aceite de cacahuete", "aceite de trufa",
    "aceite de canola", "aceite de pepita de uva", "aceite vegetal",
    # caldos (son ingredientes propios, NO colapsar a pollo/carne)
    "caldo de pollo", "caldo de carne", "caldo de verduras",
    "caldo de pescado", "caldo de ave", "caldo de huesos",
    # panes derivados
    "pan rallado", "pan de molde", "pan brioche", "pan pita",
    "pan de centeno", "pan integral", "pan molido",
    # harinas
    "harina de trigo", "harina de fuerza", "harina de almendra",
    "harina de arroz", "harina de maiz", "harina de garbanzo",
    "harina de reposteria", "harina integral",
    # salsas
    "salsa de soja", "salsa de tomate", "salsa de pescado",
    "salsa de ostras", "salsa barbacoa", "salsa hoisin",
    "salsa pesto", "salsa inglesa", "salsa sriracha",
    "salsa bruja",
    # purés / concentrados / conservas de tomate
    "pure de tomate", "pure de patata", "tomate frito",
    "tomate concentrado", "tomate triturado", "tomate seco",
    "tomate cherry", "tomate maduro", "tomate pera",
    # vinos (variedad relevante)
    "vino blanco", "vino tinto", "vino de jerez", "vino de oporto",
    "vino de arroz", "vino dulce",
    # vinagres
    "vinagre de vino", "vinagre balsamico", "vinagre de sidra",
    "vinagre de manzana", "vinagre de jerez",
    # quesos (variedad = ingrediente distinto)
    "queso parmesano", "queso manchego", "queso cheddar",
    "queso emmental", "queso mozzarella", "queso feta",
    "queso azul", "queso de cabra", "queso fresco", "queso crema",
    "queso cremoso", "queso ricotta", "queso mascarpone",
    "queso gouda", "queso gruyere", "queso cabrales",
    # pimientos (color = variedad)
    "pimiento rojo", "pimiento verde", "pimiento amarillo",
    "pimiento del piquillo", "pimiento choricero", "pimiento de padron",
    # pimienta (color y tipo)
    "pimienta negra", "pimienta blanca", "pimienta de cayena",
    "pimienta de jamaica", "pimienta rosa", "pimienta gorda",
    # cebolla (color)
    "cebolla roja", "cebolla blanca", "cebolla morada",
    # azucar
    "azucar moreno", "azucar morena", "azucar glas",
    # otros compuestos con variedad/tipo significativo
    "leche de coco", "leche entera", "leche desnatada",
    "arroz basmati", "arroz de grano redondo", "arroz integral",
    "yogur griego", "yogur natural",
    "mostaza antigua",
    "sal fina", "sal gorda", "sal marina",
    "levadura seca", "levadura fresca", "levadura de panaderia",
    "mostaza de dijon",
    # (nota) fresco/seco NO son compuestos preservables por defecto:
    # se stripean como trailing. Excepciones conservadas abajo (tomate seco).
    "queso fresco", "pan duro",
    "judia verde", "haba verde",
    "chile serrano", "chile jalapeno", "chile poblano", "chile habanero",
    # otros productos derivados (no son su ingrediente base)
    "miga de pan",
    "concentrado de caldo", "pastilla de caldo",
    "extracto de vainilla",
    "polvo de hornear", "pan molido",
}

# ── Cuantificadores frontales (se descartan para quedarnos con el ingrediente)
# Orden: los mas largos primero. La regex los ancla al inicio.
LEADING_QUANTIFIERS: list[str] = [
    "dientes de", "diente de",
    "ramitas de", "ramita de",
    "hojas de", "hoja de",
    "granos de", "grano de",
    "pastillas de", "pastilla de",
    "cubos de", "cubo de",
    "copos de", "copo de",
    "lonchas de", "loncha de",
    "rodajas de", "rodaja de",
    "trozos de", "trozo de",
    "pizcas de", "pizca de",
    "cucharadas de", "cucharada de",
    "cucharaditas de", "cucharadita de",
    "tazas de", "taza de",
    "vasos de", "vaso de",
    "manojos de", "manojo de",
    "pellizcos de", "pellizco de",
    "gotas de", "gota de",
    "botes de", "bote de",
    "latas de", "lata de",
    "paquetes de", "paquete de",
    "sobres de", "sobre de",
    "obleas de", "oblea de",
    "panecillos de", "panecillo de",
    "bollos de", "bollo de",
    "mini panes de", "panes de",
]

# ── Cortes de carne: despues del corte, el ingrediente base es la carne ──────
# "filete de pechuga de pollo" -> strip "filete de pechuga de" -> "pollo"
CUT_PREFIXES: list[str] = [
    "pechugas de", "pechuga de",
    "filetes de pechuga de", "filete de pechuga de",
    "filetes de", "filete de",
    "muslos de", "muslo de",
    "contramuslos de", "contramuslo de",
    "solomillos de", "solomillo de",
    "lomos de", "lomo de",
    "chuletas de", "chuleta de",
    "costillas de", "costilla de",
    "piernas de", "pierna de",
    "patas de", "pata de",
    "carre de", "carres de",
    "aguja de",
    "carne picada de", "carne molida de",
    "carnes picadas de", "carnes molidas de",
    "carne de",
    "pulpa de",
    "panceta de",
    "yemas de", "yema de",
    "claras de", "clara de",
]

# ── Modificadores de preparacion al final (no son variedad) ──────────────────
# Estos adjetivos describen COMO se prepara, no QUE es. Se eliminan.
TRAILING_PREP_WORDS: list[str] = [
    "picado", "picada", "picados", "picadas",
    "rallado", "rallada", "rallados", "ralladas",
    "molido", "molida", "molidos", "molidas",
    "triturado", "triturada", "triturados", "trituradas",
    "deshidratado", "deshidratada", "deshidratados", "deshidratadas",
    "cocido", "cocida", "cocidos", "cocidas",
    "troceado", "troceada", "troceados", "troceadas",
    "frito", "frita", "fritos", "fritas",
    "congelado", "congelada", "congelados", "congeladas",
    "cortado", "cortada", "cortados", "cortadas",
    "batido", "batida", "batidos", "batidas",
    "fileteado", "fileteada", "fileteados", "fileteadas",
    "pelado", "pelada", "pelados", "peladas",
    "limpio", "limpia", "limpios", "limpias",
    "desmenuzado", "desmenuzada", "desmenuzados", "desmenuzadas",
    "tostado", "tostada", "tostados", "tostadas",
    "prensado", "prensada", "prensados", "prensadas",
    "laminado", "laminada", "laminados", "laminadas",
    "entero", "entera", "enteros", "enteras",
    "crudo", "cruda", "crudos", "crudos",
    "maduro", "madura", "maduros", "maduras",  # "tomate maduro" es compuesto aparte
    "harinoso", "harinosa", "harinosos", "harinosas",
    # fresco/seco: el compound check (pre-trailing) preserva las excepciones
    # (tomate seco, queso fresco, pan duro). El resto colapsa al nombre base.
    "fresco", "fresca", "frescos", "frescas",
    "seco", "seca", "secos", "secas",
    "lechal", "lechales",
    "dulce", "dulces",  # vino dulce es compuesto, si no cae -> colapsa
    "cocinado", "cocinada", "cocinados", "cocinadas",
    "desmenuzado", "desmenuzada", "desmenuzados", "desmenuzadas",
]

# Multi-palabra trailing (se quitan iterativamente)
TRAILING_PREP_PHRASES: list[str] = [
    "recien molido", "recien molida", "recien molidos", "recien molidas",
    "recien picado", "recien picada",
    "en polvo", "en grano", "en granos",
    "en conserva", "en rodajas", "en rodaja", "en trozos", "en trozo",
    "en cubos", "en cubo", "en lata", "en aceite",
    "al gusto",
    "sin piel", "sin hueso", "sin huesos",
    "sin semillas", "sin semilla", "sin pepitas", "sin pepita",
    "sin nervios", "sin nervio", "sin corteza", "sin sal", "sin grasa",
    "sin piel ni hueso", "sin piel ni huesos",
    "ni piel ni hueso", "ni piel ni huesos",
    "con hueso", "con huesos", "con piel", "con corteza",
    "para freir", "para cocinar", "de guarnicion",
    "a la antigua", "virgen extra", "extra virgen",
    "instantanea", "instantaneo",
    "bajo en grasa", "baja en grasa",
    "recien exprimido", "recien exprimida",
    "recien exprimidos", "recien exprimidas",
]

# ── Singularizacion (plural ES -> singular) con excepciones ──────────────────
# ── Alias canonicos finales: se aplican al resultado, despues de todo ───────
# Unifican formas equivalentes que el pipeline no colapsa solo.
FINAL_ALIAS_MAP: dict[str, str] = {
    "mostaza dijon": "mostaza de dijon",
}


_SINGULAR_EXCEPTIONS: dict[str, str] = {
    "nueces": "nuez", "peces": "pez", "luces": "luz",
    "cruces": "cruz", "raices": "raiz",
    "lunes": "lunes", "martes": "martes", "miercoles": "miercoles",
    "jueves": "jueves", "viernes": "viernes",
    "analisis": "analisis", "crisis": "crisis",
    # palabras que NO son plural aunque acaben en s
    "gas": "gas", "tos": "tos", "mes": "mes", "pues": "pues",
    "mas": "mas", "tres": "tres",
}


# ═════════════════════════════════════════════════════════════════════════════
# Implementacion
# ═════════════════════════════════════════════════════════════════════════════

def _strip_accents(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _preclean(s: str) -> str:
    s = s.strip().lower()
    s = _strip_accents(s)
    # quita parentesis y su contenido: "huevo (de gallina)" -> "huevo"
    s = re.sub(r"\([^)]*\)", "", s)
    # la coma de Cookidoo suele separar anotaciones ("carne, sin hueso") pero
    # a veces lleva info util ("jitomate, maduro" == "jitomate maduro"). La
    # tratamos como espacio; los anotadores inutiles los limpia el trailing-strip.
    s = s.replace(",", " ")
    # colapsa espacios
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _apply_token_aliases(s: str) -> str:
    """Sustituye palabras completas segun TOKEN_ALIASES."""
    tokens = s.split()
    out = [TOKEN_ALIASES.get(t, t) for t in tokens]
    return " ".join(out)


def _strip_leading(s: str, prefixes: list[str]) -> str:
    """Si s empieza con alguno de prefixes (orden de lista), lo quita. Una pasada."""
    for p in prefixes:
        if s == p:
            return ""
        if s.startswith(p + " "):
            return s[len(p) + 1:]
    return s


def _singularize_word(w: str) -> str:
    if w in _SINGULAR_EXCEPTIONS:
        return _SINGULAR_EXCEPTIONS[w]
    if len(w) <= 3:
        return w
    # -ces -> -z  (nueces->nuez ya en excepciones, cubre el resto)
    if w.endswith("ces"):
        return w[:-3] + "z"
    # -es tras consonante solida suele ser plural real (panes->pan, limones->limon)
    if w.endswith("es") and len(w) > 3:
        prev = w[-3]
        if prev in "lnrsdjz":
            return w[:-2]
        # si no, tratar como plural simple (tomates->tomate, dientes->diente)
        return w[:-1]
    if w.endswith("s"):
        return w[:-1]
    return w


def _singularize(s: str) -> str:
    return " ".join(_singularize_word(w) for w in s.split())


def _match_compound_prefix(s: str) -> str | None:
    """Si s empieza con (o es igual a) un compuesto conocido, devuelve el compuesto.
    Prioriza el match mas largo para que "aceite de oliva virgen extra" colapse
    a "aceite de oliva" (en set) y no se quede en "aceite"."""
    candidates = sorted(COMPOUND_PRESERVE, key=len, reverse=True)
    for c in candidates:
        if s == c or s.startswith(c + " "):
            return c
    return None


def _strip_trailing_modifiers(s: str) -> str:
    """Quita iterativamente frases y palabras de preparacion al final hasta estabilizar."""
    # frases multi-palabra primero (orden: mas largas primero)
    phrases = sorted(TRAILING_PREP_PHRASES, key=len, reverse=True)
    changed = True
    while changed:
        changed = False
        for p in phrases:
            if s.endswith(" " + p) or s == p:
                s = s[: -len(p)].strip()
                changed = True
                break
        if changed:
            continue
        # palabras sueltas
        tokens = s.split()
        while tokens and tokens[-1] in TRAILING_PREP_WORDS:
            tokens.pop()
            changed = True
        s = " ".join(tokens)
    return s


def canonicalize(raw: str) -> str:
    """Devuelve el lemma canonico para un nombre crudo de ingrediente Cookidoo.

    Idempotente: canonicalize(canonicalize(x)) == canonicalize(x).
    Determinista: misma entrada -> misma salida, siempre.
    """
    if not raw or not raw.strip():
        return ""

    # 1. preclean
    s = _preclean(raw)
    if not s:
        return ""

    # 2. token aliases (regionalismos)
    s = _apply_token_aliases(s)

    # 3+4. fillers + cuantificadores frontales iterativamente.
    # "de hojas de perejil fresco" necesita strip "de" -> "hojas de ..." ->
    # strip "hojas de" -> "perejil fresco". Una sola pasada no basta.
    fillers = ["del", "de", "con", "sin", "para", "a", "al"]
    quants = sorted(LEADING_QUANTIFIERS, key=len, reverse=True)
    while True:
        before = s
        s = _strip_leading(s, fillers)
        s = _strip_leading(s, quants)
        if s == before:
            break

    if not s:
        return ""

    # 5a. compound pre-singular (captura "caldo de verduras" que en plural esta en set)
    comp = _match_compound_prefix(s)
    if comp is not None:
        return FINAL_ALIAS_MAP.get(comp, comp)

    # 5b. singularizar TODAS las palabras
    s = _singularize(s)

    # 6. compound post-singular (ej. "tomate seco" <- "tomates secos")
    comp = _match_compound_prefix(s)
    if comp is not None:
        return FINAL_ALIAS_MAP.get(comp, comp)

    # 7. prefijos de corte de carne, iterativo (ej. "filete de carne de cerdo"
    # requiere quitar "filete de" y luego "carne de")
    cuts = sorted(CUT_PREFIXES, key=len, reverse=True)
    while True:
        before = s
        s = _strip_leading(s, cuts)
        if s == before:
            break
    s = _singularize(s)  # el resultado puede ser plural ("cerdos" tras "filete de cerdos")

    # 8. modificadores al final
    s = _strip_trailing_modifiers(s)

    # 9. re-chequeo compound tras pelar modificadores
    comp = _match_compound_prefix(s)
    if comp is not None:
        return FINAL_ALIAS_MAP.get(comp, comp)

    # 10. limpieza final + alias canonico
    s = re.sub(r"\s+", " ", s).strip()
    return FINAL_ALIAS_MAP.get(s, s)
