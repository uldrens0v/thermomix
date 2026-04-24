"""
recanonicalize.py — Fase 2: rellena lemma_canonical y deduplica ingredients.

Prerequisito: migrate_001.sql ya aplicado (columna lemma_canonical existe).

Pasos:
  1. Calcula lemma_canonical = canonicalize(name_display) para cada fila.
  2. Detecta grupos con mismo lemma (duplicados).
  3. Por cada grupo: elige superviviente (MIN id), redirige recipe_ingredients,
     elimina duplicados.
  4. Cambia la constraint UNIQUE de name_normalized -> lemma_canonical.
  5. Crea índices sobre lemma_canonical.

Idempotente: correrlo dos veces produce el mismo resultado.

Uso:
    python recanonicalize.py --dry-run   # solo reporta, no aplica nada
    python recanonicalize.py             # aplica cambios
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import defaultdict

import psycopg
from dotenv import load_dotenv

from normalize import canonicalize

load_dotenv()


def _find_unique_constraint(cur: psycopg.Cursor, table: str, col: str) -> str | None:
    cur.execute(
        """
        SELECT kcu.constraint_name
        FROM information_schema.key_column_usage kcu
        JOIN information_schema.table_constraints tc
          ON tc.constraint_name = kcu.constraint_name
         AND tc.table_name = kcu.table_name
        WHERE kcu.table_name = %s
          AND kcu.column_name = %s
          AND tc.constraint_type = 'UNIQUE'
        """,
        (table, col),
    )
    row = cur.fetchone()
    return row[0] if row else None


def compute_plan(cur: psycopg.Cursor) -> tuple[dict[int, str], dict[str, list[tuple[int, str]]]]:
    """Calcula lemmas y grupos. No modifica la BD."""
    cur.execute("SELECT id, name_display FROM ingredients ORDER BY id")
    rows = cur.fetchall()

    groups: dict[str, list[tuple[int, str]]] = defaultdict(list)
    lemma_map: dict[int, str] = {}

    for ing_id, name_display in rows:
        lemma = canonicalize(name_display)
        if not lemma:
            # fallback para strings extraños que canonicalize vacía
            lemma = name_display.lower().strip()
        groups[lemma].append((ing_id, name_display))
        lemma_map[ing_id] = lemma

    return lemma_map, groups


def run(dsn: str, dry_run: bool) -> None:
    tag = "[DRY-RUN]" if dry_run else "[APPLY]  "
    print(f"{tag} Conectando a Postgres...")

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM ingredients")
            total_before = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM recipe_ingredients")
            links_before = cur.fetchone()[0]

            lemma_map, groups = compute_plan(cur)
            dupes = {lm: ids for lm, ids in groups.items() if len(ids) > 1}

            print(f"{tag} ingredients antes      : {total_before}")
            print(f"{tag} recipe_ingredients antes: {links_before}")
            print(f"{tag} lemmas únicos           : {len(groups)}")
            print(f"{tag} grupos con duplicados   : {len(dupes)}")

            if dupes:
                print(f"\n--- Muestra de duplicados (primeros 15) ---")
                for lemma, members in list(dupes.items())[:15]:
                    survivor_id = min(m[0] for m in members)
                    victims = [m for m in members if m[0] != survivor_id]
                    print(
                        f"  '{lemma}': superviviente id={survivor_id}  "
                        f"eliminar={[v[0] for v in victims]}"
                    )

            if dry_run:
                print(f"\n{tag} Sin cambios. Usa sin --dry-run para aplicar.")
                return

            # ── Paso 1: rellenar lemma_canonical ────────────────────────────
            print(f"\n{tag} Rellenando lemma_canonical...")
            for ing_id, lemma in lemma_map.items():
                cur.execute(
                    "UPDATE ingredients SET lemma_canonical = %s WHERE id = %s",
                    (lemma, ing_id),
                )

            # ── Paso 2: deduplicar ───────────────────────────────────────────
            total_deleted = 0
            for lemma, members in dupes.items():
                survivor_id = min(m[0] for m in members)
                victim_ids = [m[0] for m in members if m[0] != survivor_id]
                for victim_id in victim_ids:
                    # Redirigir enlaces al superviviente; si ya existe el par, descartar
                    cur.execute(
                        """
                        INSERT INTO recipe_ingredients (recipe_id, ingredient_id, description)
                        SELECT recipe_id, %s, description
                        FROM recipe_ingredients
                        WHERE ingredient_id = %s
                        ON CONFLICT (recipe_id, ingredient_id) DO NOTHING
                        """,
                        (survivor_id, victim_id),
                    )
                    cur.execute(
                        "DELETE FROM recipe_ingredients WHERE ingredient_id = %s",
                        (victim_id,),
                    )
                    cur.execute("DELETE FROM ingredients WHERE id = %s", (victim_id,))
                    total_deleted += 1

            print(f"{tag} Ingredientes eliminados (fusionados): {total_deleted}")

            # ── Paso 3: verificar conteos ────────────────────────────────────
            cur.execute("SELECT COUNT(*) FROM ingredients")
            total_after = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM recipe_ingredients")
            links_after = cur.fetchone()[0]
            print(f"{tag} ingredients después      : {total_after}")
            print(f"{tag} recipe_ingredients después: {links_after}")

            # ── Paso 4: cambiar constraint UNIQUE ────────────────────────────
            old_constraint = _find_unique_constraint(cur, "ingredients", "name_normalized")
            new_constraint = _find_unique_constraint(cur, "ingredients", "lemma_canonical")

            if new_constraint is None:
                if old_constraint:
                    cur.execute(
                        f"ALTER TABLE ingredients DROP CONSTRAINT {old_constraint}"
                    )
                cur.execute(
                    "ALTER TABLE ingredients ADD CONSTRAINT ingredients_lemma_unique "
                    "UNIQUE (lemma_canonical)"
                )
                print(f"{tag} Constraint UNIQUE movida: name_normalized -> lemma_canonical")
            else:
                print(f"{tag} Constraint UNIQUE en lemma_canonical ya existe, sin cambios.")

            # ── Paso 5: índices ──────────────────────────────────────────────
            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS ix_ingredients_lemma_trgm
                ON ingredients USING gin (lemma_canonical gin_trgm_ops)
                """
            )

            conn.commit()
            print(f"\n{tag} OK Completado.")


def main() -> int:
    p = argparse.ArgumentParser(description="Rellena lemma_canonical y deduplica ingredients")
    p.add_argument("--dry-run", action="store_true", help="Solo reporta, no aplica cambios")
    args = p.parse_args()

    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        print("ERROR: DATABASE_URL no definida en .env")
        return 1

    run(dsn, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
