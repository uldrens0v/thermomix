-- Ontología inicial de ingredientes (Fase 7).
-- Aristas que permiten al matching encontrar variantes y derivados.
-- Seguro de ejecutar múltiples veces (ON CONFLICT DO NOTHING).
--
-- Ejecutar:  psql $DATABASE_URL -f edges_seed.sql
-- O desde Python (ver abajo).
--
-- Para añadir más aristas: mismo formato INSERT, sin borrar las existentes.
-- Criterio:
--   variant_of  -> mismo ingrediente base, diferente variedad o color
--   derived_from -> producto procesado/derivado del ingrediente base

INSERT INTO ingredient_edges (child_lemma, parent_lemma, relation) VALUES

-- Tomates: variantes de fruta fresca
('tomate cherry',      'tomate', 'variant_of'),
('tomate maduro',      'tomate', 'variant_of'),
('tomate pera',        'tomate', 'variant_of'),

-- Tomates: productos derivados (procesados)
('salsa de tomate',    'tomate', 'derived_from'),
('tomate triturado',   'tomate', 'derived_from'),
('tomate frito',       'tomate', 'derived_from'),
('tomate concentrado', 'tomate', 'derived_from'),
('pure de tomate',     'tomate', 'derived_from'),
('tomate seco',        'tomate', 'derived_from'),

-- Pimientos (color = variedad, mismo ingrediente base)
('pimiento rojo',      'pimiento', 'variant_of'),
('pimiento verde',     'pimiento', 'variant_of'),
('pimiento amarillo',  'pimiento', 'variant_of'),

-- Cebollas
('cebolla roja',       'cebolla', 'variant_of'),
('cebolla blanca',     'cebolla', 'variant_of'),
('cebolla morada',     'cebolla', 'variant_of'),

-- Arroces
('arroz basmati',      'arroz', 'variant_of'),
('arroz integral',     'arroz', 'variant_of'),

-- Leches
('leche entera',       'leche', 'variant_of'),
('leche desnatada',    'leche', 'variant_of'),
('leche de coco',      'leche', 'variant_of'),

-- Caldos (derivados de su ingrediente principal)
('caldo de pollo',     'pollo',   'derived_from'),
('caldo de pescado',   'pescado', 'derived_from'),
('caldo de carne',     'ternera', 'derived_from'),
('caldo de ave',       'pollo',   'derived_from'),

-- Pan
('pan rallado',        'pan', 'derived_from'),
('pan de molde',       'pan', 'variant_of'),

-- Vinos (tipo = variedad)
('vino blanco',        'vino', 'variant_of'),
('vino tinto',         'vino', 'variant_of')

ON CONFLICT DO NOTHING;
