-- Migración 001: añade lemma_canonical e ingredient_edges.
-- Seguro de ejecutar múltiples veces (IF NOT EXISTS).
-- Ejecutar ANTES de recanonicalize.py.

BEGIN;

CREATE EXTENSION IF NOT EXISTS pg_trgm;

ALTER TABLE ingredients
  ADD COLUMN IF NOT EXISTS lemma_canonical TEXT;

CREATE TABLE IF NOT EXISTS ingredient_edges (
  child_lemma   TEXT NOT NULL,
  parent_lemma  TEXT NOT NULL,
  relation      TEXT NOT NULL CHECK (relation IN ('variant_of', 'derived_from')),
  PRIMARY KEY (child_lemma, parent_lemma, relation)
);

CREATE INDEX IF NOT EXISTS ix_edges_parent ON ingredient_edges (parent_lemma);

COMMIT;
