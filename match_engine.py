"""
match_engine.py — Matching de recetas por ingredientes con ranking por tiers.

Interfaz principal:
    results, info = match_recipes(conn, user_inputs, limit=20)

Tiers de matching (definidos en ingredient_edges):
  1.0  Tier 1 — lemma exacto en el catalogo
  0.6  Tier 2 — variante del ingrediente (relation='variant_of')
  0.3  Tier 3 — producto derivado (relation='derived_from')

Para lemmas no reconocidos (typos de ASR de Alexa), aplica fallback por
similitud pg_trgm antes de rendirse.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import psycopg

from normalize import canonicalize

_TRGM_THRESHOLD = 0.38

_TRGM_SQL = """
    SELECT lemma_canonical
    FROM ingredients
    WHERE similarity(lemma_canonical, %s) > %s
    ORDER BY similarity(lemma_canonical, %s) DESC
    LIMIT 1
"""

# matched_count = cuántos lemmas DEL USUARIO están cubiertos por la receta.
# El GROUP BY (recipe_id, qlemma) garantiza que si la receta tiene dos
# ingredientes que cubren el mismo lemma del usuario (ej. "pollo" exacto y
# "caldo de pollo" derivado cuando el user pidió "pollo"), solo cuenta UNA VEZ
# ese lemma, al peso del tier más alto.
_MATCH_SQL = """
WITH query AS (
    SELECT unnest(%s::text[]) AS qlemma
),
matches AS (
    SELECT ri.recipe_id, q.qlemma, 1.0::REAL AS w
    FROM query q
    JOIN ingredients i ON i.lemma_canonical = q.qlemma
    JOIN recipe_ingredients ri ON ri.ingredient_id = i.id

    UNION ALL

    SELECT ri.recipe_id, q.qlemma, 0.6::REAL AS w
    FROM query q
    JOIN ingredient_edges e ON e.parent_lemma = q.qlemma AND e.relation = 'variant_of'
    JOIN ingredients i ON i.lemma_canonical = e.child_lemma
    JOIN recipe_ingredients ri ON ri.ingredient_id = i.id

    UNION ALL

    SELECT ri.recipe_id, q.qlemma, 0.3::REAL AS w
    FROM query q
    JOIN ingredient_edges e ON e.parent_lemma = q.qlemma AND e.relation = 'derived_from'
    JOIN ingredients i ON i.lemma_canonical = e.child_lemma
    JOIN recipe_ingredients ri ON ri.ingredient_id = i.id
),
best AS (
    SELECT recipe_id, qlemma, MAX(w) AS w
    FROM matches
    GROUP BY recipe_id, qlemma
)
SELECT
    b.recipe_id,
    SUM(b.w)::REAL             AS score,
    COUNT(DISTINCT b.qlemma)::INT AS matched_count,
    r.name
FROM best b
JOIN recipes r ON r.id = b.recipe_id
GROUP BY b.recipe_id, r.name
ORDER BY matched_count DESC, score DESC, b.recipe_id
LIMIT %s
"""


@dataclass
class MatchResult:
    recipe_id: str
    name: str
    score: float
    matched_count: int


@dataclass
class QueryInfo:
    """Cómo se procesó la query — útil para debug y logs."""
    original: list[str]
    lemmas: list[str]
    trgm_fallbacks: dict[str, str] = field(default_factory=dict)
    not_found: list[str] = field(default_factory=list)


def resolve_lemmas(cur: psycopg.Cursor, user_inputs: list[str]) -> QueryInfo:
    """
    Por cada string del usuario:
      1. canonicalize() para normalizar
      2. Si el lemma existe en la BD  -> OK
      3. Si no existe -> pg_trgm fallback (typo ASR)
      4. Si sigue sin existir -> not_found
    """
    cur.execute("SELECT lemma_canonical FROM ingredients")
    known: set[str] = {r[0] for r in cur.fetchall()}

    lemmas: list[str] = []
    trgm_fallbacks: dict[str, str] = {}
    not_found: list[str] = []

    for raw in user_inputs:
        lemma = canonicalize(raw)
        if not lemma:
            not_found.append(raw)
            continue

        if lemma in known:
            lemmas.append(lemma)
            continue

        # Fallback: similitud trigrama para cubrir errores de ASR
        cur.execute(_TRGM_SQL, (lemma, _TRGM_THRESHOLD, lemma))
        row = cur.fetchone()
        if row:
            resolved = row[0]
            lemmas.append(resolved)
            trgm_fallbacks[raw] = resolved
        else:
            not_found.append(raw)

    return QueryInfo(
        original=user_inputs,
        lemmas=lemmas,
        trgm_fallbacks=trgm_fallbacks,
        not_found=not_found,
    )


def match_recipes(
    conn: psycopg.Connection,
    user_inputs: list[str],
    limit: int = 20,
) -> tuple[list[MatchResult], QueryInfo]:
    """
    Recibe strings crudos del usuario (tal como llegan de Alexa ASR o CLI).
    Devuelve (resultados_rankeados, metadata_de_la_query).
    """
    with conn.cursor() as cur:
        info = resolve_lemmas(cur, user_inputs)
        if not info.lemmas:
            return [], info
        lm = info.lemmas
        cur.execute(_MATCH_SQL, (lm, limit))
        rows = cur.fetchall()

    results = [
        MatchResult(recipe_id=r[0], score=r[1], matched_count=r[2], name=r[3])
        for r in rows
    ]
    return results, info
