"""CLI para probar la búsqueda por ingredientes.

Uso:
    python search_recipes.py
    > pollo, garbanzos, cebolla
    > caldo de pollo, arroz, pimiento rojo
    > tamate, ajo          (typo -> fallback pg_trgm)
"""
from __future__ import annotations

import os
import sys

import psycopg
from dotenv import load_dotenv

from match_engine import MatchResult, QueryInfo, match_recipes


def parse_input(raw: str) -> list[str]:
    """'pollo, garbanzos y cebolla' -> ['pollo', 'garbanzos', 'cebolla']."""
    parts = [p.strip() for p in raw.split(",")]
    out: list[str] = []
    for p in parts:
        if not p:
            continue
        for sep in (" y ", " e "):
            if sep in p:
                out.extend(x.strip() for x in p.split(sep) if x.strip())
                break
        else:
            out.append(p)
    return [x for x in out if x]


def print_results(results: list[MatchResult], info: QueryInfo) -> None:
    n = len(info.lemmas)

    if info.trgm_fallbacks:
        for orig, resolved in info.trgm_fallbacks.items():
            print(f"  [trgm] '{orig}' -> '{resolved}'")
    if info.not_found:
        print(f"  [no encontrado] {', '.join(info.not_found)}")

    print(f"  Buscando: {', '.join(info.lemmas) or '(ninguno)'}")

    if not results:
        print("  Sin resultados.\n")
        return

    print(f"  {len(results)} receta(s) encontrada(s)\n")

    # Agrupa por matched_count para mostrar tiers visuales
    from collections import defaultdict
    by_count: dict[int, list[MatchResult]] = defaultdict(list)
    for r in results:
        by_count[r.matched_count].append(r)

    for count in sorted(by_count.keys(), reverse=True):
        tag = "TOTAL" if count == n else f"{count}/{n}"
        tier = by_count[count]
        print(f"  [{tag} ingrediente(s) matcheados]")
        for r in tier:
            print(f"    {r.recipe_id}  score={r.score:.1f}  {r.name}")
    print()


def main() -> int:
    load_dotenv()
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        print("Falta DATABASE_URL en .env")
        return 2

    with psycopg.connect(dsn) as conn:
        print("Escribe ingredientes separados por coma. Ctrl+C para salir.")
        print("Ejemplos:")
        print("  > pollo, garbanzos, cebolla")
        print("  > caldo de pollo, arroz")
        print("  > tomate, ajo, cebolla")
        print()

        while True:
            try:
                raw = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return 0
            if not raw:
                continue

            terms = parse_input(raw)
            if not terms:
                print("  (no he leido ningun ingrediente)\n")
                continue

            results, info = match_recipes(conn, terms)
            print_results(results, info)

    return 0


if __name__ == "__main__":
    sys.exit(main())
