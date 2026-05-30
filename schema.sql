-- Schema final (install limpia).
-- Para BD existentes: aplicar migrate_001.sql + python recanonicalize.py.

CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS recipes (
    id             TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    total_time     INT,
    active_time    INT,
    difficulty     TEXT,
    serving_size   INT,
    image_url      TEXT,
    thumbnail_url  TEXT,
    url            TEXT,
    raw_json       JSONB,
    fetched_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ingredients (
    id               SERIAL PRIMARY KEY,
    lemma_canonical  TEXT UNIQUE NOT NULL,
    name_display     TEXT NOT NULL,
    name_normalized  TEXT
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    recipe_id      TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    ingredient_id  INT  NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    description    TEXT,
    PRIMARY KEY (recipe_id, ingredient_id)
);

-- Ontología ligera: relaciones entre lemmas para el matching por tiers.
CREATE TABLE IF NOT EXISTS ingredient_edges (
  child_lemma   TEXT NOT NULL,
  parent_lemma  TEXT NOT NULL,
  relation      TEXT NOT NULL CHECK (relation IN ('variant_of', 'derived_from')),
  PRIMARY KEY (child_lemma, parent_lemma, relation)
);

-- Observabilidad: tokens que el backend no logró resolver (ver migrate_002_not_found.sql).
-- Una fila por token único, con contador de frecuencia. La BD es la única fuente
-- de verdad: nada de ingredientes no reconocidos se silencia, todos aterrizan aquí.
CREATE TABLE IF NOT EXISTS not_found (
    id          SERIAL PRIMARY KEY,
    token       TEXT UNIQUE NOT NULL,
    hit_count   INT NOT NULL DEFAULT 1,
    last_query  TEXT,
    source      TEXT,
    first_seen  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ri_ingredient        ON recipe_ingredients(ingredient_id);
CREATE INDEX IF NOT EXISTS idx_ri_recipe            ON recipe_ingredients(recipe_id);
CREATE INDEX IF NOT EXISTS ix_ingredients_lemma_trgm ON ingredients USING gin (lemma_canonical gin_trgm_ops);
CREATE INDEX IF NOT EXISTS ix_edges_parent          ON ingredient_edges (parent_lemma);
CREATE INDEX IF NOT EXISTS ix_not_found_hits        ON not_found (hit_count DESC);
