"""Corre canonicalize() sobre todos los ingredientes reales de la BD y reporta:
  - Cuantos lemmas distintos salen (vs 1131 filas actuales).
  - Top-30 grupos por tamaño (valida que los colapsos son razonables).
  - Outputs sospechosos (largos, con prefijos/sufijos no limpiados).

Script exploratorio, no parte del codigo de produccion.
"""
from __future__ import annotations

import asyncio
import os
import sys
from collections import defaultdict

import psycopg
from dotenv import load_dotenv

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from normalize import canonicalize


async def main() -> None:
    load_dotenv()
    dsn = os.environ["DATABASE_URL"]
    async with await psycopg.AsyncConnection.connect(dsn) as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT i.name_display,
                       (SELECT COUNT(*) FROM recipe_ingredients ri
                        WHERE ri.ingredient_id = i.id) AS n
                FROM ingredients i
                """
            )
            rows = await cur.fetchall()

    groups: dict[str, list[tuple[str, int]]] = defaultdict(list)
    total_uses = 0
    for name_display, n in rows:
        lemma = canonicalize(name_display)
        groups[lemma].append((name_display, n))
        total_uses += n

    print(f"Filas originales: {len(rows)}")
    print(f"Lemmas canonicos: {len(groups)}")
    print(f"Reduccion:        {len(rows) - len(groups)} ({100*(len(rows)-len(groups))/len(rows):.1f}%)")
    print(f"Usos totales:     {total_uses}")
    print()

    ranked = sorted(
        groups.items(),
        key=lambda kv: sum(n for _, n in kv[1]),
        reverse=True,
    )

    print("== TOP 30 lemmas por uso total (variantes colapsadas) ============")
    for lemma, members in ranked[:30]:
        total = sum(n for _, n in members)
        top_variants = sorted(members, key=lambda x: -x[1])[:4]
        variants_str = ", ".join(f"{d!r}({n})" for d, n in top_variants)
        extra = f" +{len(members)-4} mas" if len(members) > 4 else ""
        print(f"  {lemma!r:35s} uses={total:4d} variantes={len(members):2d}")
        print(f"    ej: {variants_str}{extra}")

    print()
    print("== LEMMAS SOSPECHOSOS (output largo o con patrones no limpiados) ==")
    sus_patterns = (
        lambda s: len(s.split()) >= 4,
        lambda s: s.startswith("de "),
        lambda s: " de " in s and not any(c in s for c in (
            "aceite de", "caldo de", "salsa de", "pure de", "vino de",
            "vinagre de", "queso de", "harina de", "leche de", "pan de",
            "pastilla de", "pimiento de", "pimienta de", "miga de",
            "mostaza de", "concentrado de", "extracto de", "chile de")),
        lambda s: any(w in s.split() for w in [
            "picado", "rallado", "molido", "triturado", "fresco", "seco",
            "cocido", "frito", "troceado", "tostado", "entero",
        ]) and len(s.split()) > 1 and s not in {
            "perejil fresco", "tomillo fresco", "romero fresco",
            "cilantro fresco", "menta fresca", "albahaca fresca",
            "eneldo fresco", "jengibre fresco", "tomillo seco",
            "oregano seco", "laurel seco", "pan duro", "tomate seco",
            "queso fresco",
        },
    )
    sus: list[tuple[str, list[tuple[str, int]]]] = []
    for lemma, members in ranked:
        if any(p(lemma) for p in sus_patterns):
            sus.append((lemma, members))

    for lemma, members in sus[:30]:
        total = sum(n for _, n in members)
        sample = sorted(members, key=lambda x: -x[1])[0]
        print(f"  {lemma!r:50s} uses={total:3d}  ej: {sample[0]!r}")
    if len(sus) > 30:
        print(f"  ... +{len(sus) - 30} sospechosos mas")
    print(f"  TOTAL sospechosos: {len(sus)}")


if __name__ == "__main__":
    asyncio.run(main())
