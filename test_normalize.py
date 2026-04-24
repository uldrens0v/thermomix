"""Tests de canonicalize() contra muestras reales de la BD.

Ejecucion:
    python test_normalize.py              # corre todos, imprime KO
    python test_normalize.py -v           # imprime tambien los OK
"""
from __future__ import annotations

import sys

from normalize import canonicalize


# (input_crudo, lemma_esperado, categoria_del_test)
CASES: list[tuple[str, str, str]] = [
    # ── leading "de " trivial ────────────────────────────────────────────────
    ("de sal", "sal", "leading-de"),
    ("de agua", "agua", "leading-de"),
    ("de azucar", "azucar", "leading-de"),
    ("de cebolla", "cebolla", "leading-de"),
    ("de leche", "leche", "leading-de"),
    ("de mantequilla", "mantequilla", "leading-de"),
    ("de mostaza", "mostaza", "leading-de"),
    ("de miel", "miel", "leading-de"),
    ("de harina", "harina", "leading-de"),
    ("de vinagre", "vinagre", "leading-de"),
    ("de mayonesa", "mayonesa", "leading-de"),
    ("de maicena", "maicena", "leading-de"),

    # ── plurales -> singular ─────────────────────────────────────────────────
    ("huevos", "huevo", "plural"),
    ("tomates", "tomate", "plural"),
    ("aguacates", "aguacate", "plural"),
    ("panes", "pan", "plural"),
    ("cebollas", "cebolla", "plural"),
    ("zanahorias", "zanahoria", "plural"),
    ("garbanzos", "garbanzo", "plural"),
    ("patatas", "patata", "plural"),
    ("nueces", "nuez", "plural-exception"),
    ("limones", "limon", "plural"),

    # ── cuantificadores frontales ────────────────────────────────────────────
    ("dientes de ajo", "ajo", "quantifier"),
    ("diente de ajo", "ajo", "quantifier"),
    ("hojas de lechuga", "lechuga", "quantifier"),
    ("hoja de laurel", "laurel", "quantifier"),
    ("granos de pimienta negra", "pimienta negra", "quantifier+compound"),
    ("ramita de perejil fresco", "perejil", "quantifier+trailing"),
    ("pizca de sal", "sal", "quantifier"),
    ("cucharada de aceite", "aceite", "quantifier"),
    ("pastilla de caldo de pollo", "caldo de pollo", "quantifier+compound"),
    ("cubo de caldo de verduras", "caldo de verduras", "quantifier+compound"),
    ("lata de tomate", "tomate", "quantifier"),
    ("bote de mayonesa", "mayonesa", "quantifier"),

    # ── cortes de carne (se colapsan al animal) ──────────────────────────────
    ("de pechuga de pollo", "pollo", "cut"),
    ("de filete de pechuga de pollo", "pollo", "cut"),
    ("de solomillo de cerdo", "cerdo", "cut"),
    ("de lomo de cerdo", "cerdo", "cut"),
    ("de carne de cordero", "cordero", "cut"),
    ("de carne picada de cerdo", "cerdo", "cut"),
    ("de carne picada de ternera", "ternera", "cut"),
    ("de carne molida de res", "ternera", "cut+regionalism"),
    ("de contramuslos de pollo", "pollo", "cut"),
    ("de pierna de cordero", "cordero", "cut"),
    ("de costillas de cerdo", "cerdo", "cut"),
    ("chuleta de cordero", "cordero", "cut"),

    # ── compuestos preservados (no colapsar a la cabeza) ─────────────────────
    ("aceite de oliva", "aceite de oliva", "compound"),
    ("de aceite de oliva", "aceite de oliva", "compound"),
    ("de aceite de oliva virgen extra", "aceite de oliva", "compound-variety"),
    ("de aceite de oliva extra virgen", "aceite de oliva", "compound-variety"),
    ("de aceite de girasol", "aceite de girasol", "compound"),
    ("de aceite vegetal", "aceite vegetal", "compound"),
    ("de caldo de pollo", "caldo de pollo", "compound"),
    ("de caldo de verduras", "caldo de verduras", "compound"),
    ("de pan rallado", "pan rallado", "compound"),
    ("de salsa de soja", "salsa de soja", "compound"),
    ("de pure de patata", "pure de patata", "compound"),
    ("de pure de tomate", "pure de tomate", "compound"),
    ("de tomate concentrado", "tomate concentrado", "compound"),
    ("de tomate triturado en conserva", "tomate triturado", "compound"),
    ("tomates secos", "tomate seco", "compound-plural"),
    ("de tomates secos en aceite", "tomate seco", "compound-plural-mod"),
    ("de vino blanco", "vino blanco", "compound"),
    ("de vino tinto", "vino tinto", "compound"),
    ("de vino blanco seco", "vino blanco", "compound-trailing"),
    ("de queso parmesano", "queso parmesano", "compound"),
    ("de queso cheddar rallado", "queso cheddar", "compound-trailing"),
    ("de queso de cabra", "queso de cabra", "compound"),
    ("de pimiento rojo", "pimiento rojo", "compound"),
    ("de pimiento verde", "pimiento verde", "compound"),
    ("pimientos rojos", "pimiento rojo", "compound-plural"),
    ("de pimienta negra molida", "pimienta negra", "compound-trailing"),
    ("de pimienta negra recien molida", "pimienta negra", "compound-trailing"),
    ("de azucar moreno", "azucar moreno", "compound"),
    ("de azucar morena", "azucar morena", "compound"),
    ("de leche de coco", "leche de coco", "compound"),
    ("de harina de trigo", "harina de trigo", "compound"),
    ("de harina de fuerza", "harina de fuerza", "compound"),
    ("de mostaza de dijon", "mostaza de dijon", "compound"),
    ("mostaza dijon", "mostaza de dijon", "compound-final-alias"),
    ("de arroz basmati", "arroz basmati", "compound"),
    ("de sal fina", "sal fina", "compound"),
    ("de sal marina", "sal marina", "compound"),
    ("de yogur griego", "yogur griego", "compound"),
    ("de perejil fresco", "perejil", "trailing-fresco"),
    ("de tomillo seco", "tomillo", "trailing-seco"),
    ("de jengibre fresco", "jengibre", "trailing-fresco"),
    ("de cebolla roja", "cebolla roja", "compound"),
    ("de tomate seco", "tomate seco", "compound-sundried-exception"),
    ("de queso fresco", "queso fresco", "compound-fresh-cheese-exception"),
    ("de pan duro", "pan duro", "compound-stale-bread-exception"),

    # ── regionalismos LatAm -> ES ────────────────────────────────────────────
    ("de palta", "aguacate", "regionalism"),
    ("de papa", "patata", "regionalism"),
    ("de papas", "patata", "regionalism-plural"),
    ("de papas harinosas", "patata", "regionalism-plural"),  # "harinosas" trailing strip
    ("de jitomate", "tomate", "regionalism"),
    ("jitomates", "tomate", "regionalism-plural"),
    ("de jitomate triturado", "tomate triturado", "regionalism+compound"),
    ("de jitomate, maduro", "tomate maduro", "regionalism+comma+compound"),
    ("de pure de jitomate", "pure de tomate", "regionalism+compound"),
    ("de repollo", "col", "regionalism"),
    ("de repollo blanco", "col blanco", "regionalism-preserve-variety"),
    ("de salsa de soya", "salsa de soja", "regionalism+compound"),
    ("de aceite de ajonjoli", "aceite de sesamo", "regionalism+compound"),

    # ── adjetivos de preparacion al final (se quitan) ────────────────────────
    ("de cebolla picada", "cebolla", "trailing-prep"),
    ("de zanahoria rallada", "zanahoria", "trailing-prep"),
    ("de ajo en polvo", "ajo", "trailing-prep"),
    ("de comino molido", "comino", "trailing-prep"),
    ("de canela molida", "canela", "trailing-prep"),
    ("de nuez moscada molida", "nuez moscada", "trailing-prep"),
    ("champinon fresco", "champinon", "trailing-fresco"),
    ("de garbanzos cocidos", "garbanzo", "trailing-prep"),
    ("de almendra molida", "almendra", "trailing-prep"),
    ("de aceite para freir", "aceite", "trailing-phrase"),
    ("de tomate entero en conserva", "tomate", "trailing-phrases"),
    ("yema de huevo (de gallina)", "huevo", "parens+quantifier"),

    # ── casos reales de la BD (bugs encontrados en el reporte) ──────────────
    ("hoja de laurel seca", "laurel", "real-bug-gender-agreement"),
    ("hojas de laurel secas", "laurel", "real-bug-plural-gender"),
    ("de hojas de perejil fresco", "perejil", "real-bug-iter-filler-quant"),
    ("de carne de cordero en trozos, sin nervios", "cordero", "real-bug-comma-plurals"),
    ("de carne de cerdo limpia, en cubos", "cerdo", "real-bug-comma-limpia"),
    ("de jugo de limon recien exprimido", "zumo de limon", "real-bug-jugo-alias"),
    ("de carne molida de res", "ternera", "real-bug-res-alias"),
    ("piernas de cordero lechal con hueso", "cordero", "real-bug-lechal-con-hueso"),
    ("de romero seco desmenuzado", "romero", "real-bug-romero"),
    ("de carne de pollo sin piel ni huesos", "pollo", "real-bug-sin-piel-ni-huesos"),

    # ── parentesis y comas ───────────────────────────────────────────────────
    ("de carne de cordero, sin hueso", "cordero", "comma+cut"),
    ("chile fresco (guindilla)", "chile", "parens+trailing-fresco"),
    ("pastilla de caldo de pollo (para 0,5 l.)", "caldo de pollo", "parens+compound"),
    ("de garbanzos cocidos (en conserva)", "garbanzo", "parens+trailing"),

    # ── idempotencia (salida de canonicalize debe ser punto fijo) ────────────
    ("sal", "sal", "idempotent"),
    ("ajo", "ajo", "idempotent"),
    ("aceite de oliva", "aceite de oliva", "idempotent"),
    ("pollo", "pollo", "idempotent"),
    ("pimiento rojo", "pimiento rojo", "idempotent"),

    # ── vacios / ruido ───────────────────────────────────────────────────────
    ("", "", "empty"),
    ("   ", "", "whitespace"),
    ("de", "", "only-filler"),
]


def main() -> int:
    verbose = "-v" in sys.argv
    passed = 0
    failed: list[tuple[str, str, str, str]] = []

    for raw, expected, category in CASES:
        actual = canonicalize(raw)
        ok = actual == expected
        if ok:
            passed += 1
            if verbose:
                print(f"  OK  [{category}] {raw!r:50s} -> {actual!r}")
        else:
            failed.append((raw, expected, actual, category))

    print()
    print(f"Total: {len(CASES)}   OK: {passed}   KO: {len(failed)}")
    if failed:
        print()
        print("FALLOS:")
        for raw, expected, actual, category in failed:
            print(f"  [{category}]")
            print(f"    input    : {raw!r}")
            print(f"    esperado : {expected!r}")
            print(f"    actual   : {actual!r}")
        return 1

    # chequeo explicito de idempotencia sobre TODOS los outputs
    print()
    print("Chequeo de idempotencia...")
    breaks = 0
    for raw, _, _ in CASES:
        once = canonicalize(raw)
        twice = canonicalize(once)
        if once != twice:
            print(f"  NO idempotente: {raw!r} -> {once!r} -> {twice!r}")
            breaks += 1
    if breaks:
        print(f"  {breaks} casos no idempotentes.")
        return 1
    print(f"  OK (todos los {len(CASES)} outputs son punto fijo)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
