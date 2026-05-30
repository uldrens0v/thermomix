-- migrate_002_not_found.sql
-- Crea la tabla de observabilidad `not_found`: registra los tokens que el
-- backend NO logro resolver contra `ingredients` (ni por canonicalizacion ni
-- por fallback pg_trgm). Una fila por token unico, con contador de frecuencia
-- y la ultima frase en que aparecio. Sirve para descubrir vocabulario faltante
-- y sesgar futuras corridas de ingesta (VARIETY_QUERIES).
--
-- Idempotente: re-ejecutable sin efectos colaterales.

CREATE TABLE IF NOT EXISTS not_found (
    id          SERIAL PRIMARY KEY,
    token       TEXT UNIQUE NOT NULL,            -- token no reconocido (minusculas, sin tildes)
    hit_count   INT NOT NULL DEFAULT 1,          -- veces que se ha pedido
    last_query  TEXT,                            -- ultima frase completa donde aparecio
    source      TEXT,                            -- endpoint origen ('/match-text', '/match')
    first_seen  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_not_found_hits ON not_found (hit_count DESC);
