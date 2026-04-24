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

CREATE INDEX IF NOT EXISTS idx_ri_ingredient        ON recipe_ingredients(ingredient_id);
CREATE INDEX IF NOT EXISTS idx_ri_recipe            ON recipe_ingredients(recipe_id);
CREATE INDEX IF NOT EXISTS ix_ingredients_lemma_trgm ON ingredients USING gin (lemma_canonical gin_trgm_ops);
CREATE INDEX IF NOT EXISTS ix_edges_parent          ON ingredient_edges (parent_lemma);
