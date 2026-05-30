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
('vino tinto',         'vino', 'variant_of'),

-- =====================================================================
-- Fase 14 (2026-05-09): edges descubiertos por auditoria SQL del catalogo
-- de ingredientes. Buscan lemmas hijo que contienen el lemma padre y los
-- vinculan como variant_of. Reduce el problema de "arroz de grano redondo"
-- (lemma propio) que antes no matcheaba al pedir "arroz".
-- =====================================================================

-- Aceites
('aceite de oliva',    'aceite', 'variant_of'),
('aceite de girasol',  'aceite', 'variant_of'),
('aceite vegetal',     'aceite', 'variant_of'),
('aceite de sesamo',   'aceite', 'variant_of'),
('aceite de coco',     'aceite', 'variant_of'),

-- Quesos (todos los tipos comerciales son intercambiables a efectos de busqueda)
('queso parmesano',    'queso', 'variant_of'),
('queso cheddar',      'queso', 'variant_of'),
('queso feta',         'queso', 'variant_of'),
('queso manchego',     'queso', 'variant_of'),
('queso mascarpone',   'queso', 'variant_of'),
('queso de cabra',     'queso', 'variant_of'),
('queso cremoso',      'queso', 'variant_of'),
('queso crema',        'queso', 'variant_of'),

-- Azucar
('azucar glas',        'azucar', 'variant_of'),
('azucar moreno',      'azucar', 'variant_of'),
('azucar morena',      'azucar', 'variant_of'),
('azucar refinada',    'azucar', 'variant_of'),
('azucar vainillado',  'azucar', 'variant_of'),

-- Pimienta
('pimienta negra',     'pimienta', 'variant_of'),
('pimienta blanca',    'pimienta', 'variant_of'),
('pimienta de cayena', 'pimienta', 'variant_of'),

-- Harinas
('harina de fuerza',     'harina', 'variant_of'),
('harina de reposteria', 'harina', 'variant_of'),
('harina de trigo',      'harina', 'variant_of'),
('harina integral',      'harina', 'variant_of'),

-- Chocolates
('chocolate blanco',     'chocolate', 'variant_of'),
('chocolate amargo',     'chocolate', 'variant_of'),
('chocolate negro',      'chocolate', 'variant_of'),
('chocolate fondant para postr', 'chocolate', 'variant_of'),

-- Caldos (variant_of su lemma raiz "caldo"; el seed inicial los tenia como
-- derived_from de pollo/pescado/etc, son edges complementarios)
('caldo de verduras',  'caldo', 'variant_of'),
('caldo de pescado',   'caldo', 'variant_of'),
('caldo de pollo',     'caldo', 'variant_of'),
('caldo de carne',     'caldo', 'variant_of'),

-- Vinagres
('vinagre balsamico',  'vinagre', 'variant_of'),
('vinagre de vino',    'vinagre', 'variant_of'),
('vinagre de manzana', 'vinagre', 'variant_of'),
('vinagre de arroz',   'vinagre', 'variant_of'),

-- Vainilla (formas comerciales)
('vainilla liquida',   'vainilla', 'variant_of'),
('vaina de vainilla',  'vainilla', 'variant_of'),
('helado de vainilla', 'vainilla', 'variant_of'),
('extracto de vainilla','vainilla', 'variant_of'),

-- Yogur
('yogur griego',       'yogur', 'variant_of'),
('yogur natural',      'yogur', 'variant_of'),

-- Arroces (complemento al seed inicial)
('arroz de grano redondo', 'arroz', 'variant_of'),

-- Limones (formas en las que aparece en recetas)
('zumo de limon',          'limon', 'variant_of'),
('zumo de limon amarillo', 'limon', 'variant_of'),
('piel de limon',          'limon', 'variant_of'),
('tira de piel de limon',  'limon', 'variant_of'),
('limon amarillo',         'limon', 'variant_of'),

-- Otros sueltos
('aceituna negra',         'aceituna',   'variant_of'),
('corazon de alcachofa',   'alcachofa',  'variant_of'),
('ramillete de brocoli',   'brocoli',    'variant_of'),
('ramillete de coliflor',  'coliflor',   'variant_of'),
('chile rojo',             'chile',      'variant_of'),
('cebolleta tierna',       'cebolleta',  'variant_of'),
('espinaca baby',          'espinaca',   'variant_of'),
('hebra de azafran',       'azafran',    'variant_of'),
('huevo duro',             'huevo',      'variant_of'),
('langostino crudo mediano','langostino','variant_of'),
('leche condensada',       'leche',      'variant_of'),
('leche evaporada',        'leche',      'variant_of'),
('mostaza de dijon',       'mostaza',    'variant_of'),
('pan molido',             'pan',        'variant_of'),
('sal fina',               'sal',        'variant_of'),
('sal gorda',              'sal',        'variant_of'),
('palo de canela',         'canela',     'variant_of'),
('cubito de hielo',        'hielo',      'variant_of'),
('zumo de lima',           'lima',       'variant_of'),
('zumo de naranja',        'naranja',    'variant_of'),
('tira de piel de naranja','naranja',    'variant_of'),
('crema para batir',       'crema',      'variant_of'),
('crema acida',            'crema',      'variant_of')

ON CONFLICT DO NOTHING;
