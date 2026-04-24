# Conocimientos — diseño del matching por ingredientes (TFG Thermomix)

Documento de continuidad: resume decisiones, estado actual y dudas abiertas
sobre el sistema de búsqueda por ingredientes para la skill de Alexa.

---

## 1. El problema

La skill de Alexa recibe por voz una lista de ingredientes y debe devolver
recetas del catálogo local (sincronizado de Cookidoo) que los contengan.

El catálogo tiene **nombres muy heterogéneos**:

- `"de sal"`, `"dientes de ajo"`, `"de pollo"` — prefijos de cantidad/preposición.
- `"jitomate"` (LatAm), `"papa"` (LatAm), `"palta"` (Cono Sur) mezclados con `"tomate"`, `"patata"`, `"aguacate"` — Cookidoo mezcla léxico.
- `"aceite de oliva virgen extra"` vs `"aceite de oliva"` — variantes de un mismo ingrediente.
- `"pechuga de pollo sin piel ni hueso"` — cortes + adjetivos de preparación.
- `"tomate cherry"`, `"tomate seco"`, `"tomate frito"` — ingredientes **distintos** de `tomate` a secas.

**Datos reales (hoy):** 300 recetas, 1.131 filas en `ingredients`, 4.489 enlaces en `recipe_ingredients`.

**Escalará a ~10×** con el cron diario.

---

## 2. Decisión de diseño: normalización determinista

### Por qué NO un LLM (ej. Groq gratis)

Se descartó aunque es tentador:

- **No-determinismo**: misma entrada → salidas distintas entre runs → fragmenta el catálogo.
- **Compuestos ambiguos**: un LLM decidirá a veces que `"caldo de pollo" == "pollo"` y a veces no.
- **Regionalismos**: `"papa"` puede ser "patata" o "papa" (ambas válidas en ES). Con dict tú decides una vez.
- **Rate limits** y dependencia externa en un pipeline que debería ser offline.
- **Reproducibilidad**: debuggear por qué no matcheó es imposible con LLM.

### Por qué reglas + diccionarios

- Determinista, idempotente, testeable unitariamente.
- Los datos reales muestran que el 90% del problema es morfología española predecible.
- La "cola larga" (~10%) se mete en diccionarios explícitos que tú controlas.

---

## 3. Arquitectura del normalizador (`normalize.py`)

Pipeline de 10 pasos aplicado por `canonicalize(raw: str) -> str`:

```
 1. preclean          lower, sin tildes, sin parentesis, coma -> espacio
 2. token_aliases     word-level (palta->aguacate, jugo->zumo, res->ternera)
 3+4. leading_*       fillers (de/del/con/sin) + cuantificadores (dientes de,
                      ramita de, pastilla de) ITERATIVO hasta estabilizar.
                      Esto captura "de hojas de perejil fresco".
 5a. compound_pre     si empieza con un compuesto registrado -> return
                      (captura "caldo de verduras" antes de singularizar)
 5b. singularize      plural -> singular en cada palabra
 6. compound_post     re-check post-singular (captura "tomate seco" <- "tomates secos")
 7. cut_prefix        ITERATIVO: quita "pechuga de", "filete de", "carne de",
                      "filete de carne de cerdo" requiere dos pasadas
 8. trailing_mods     quita adjetivos de preparación (picado, rallado,
                      fresco, seco, en polvo, sin hueso, recién molido)
 9. compound_final    última verificación por si trailing-strip revela un compuesto
10. final_alias       FINAL_ALIAS_MAP para casos residuales (mostaza dijon ->
                      mostaza de dijon)
```

### Diccionarios clave (en `normalize.py`)

- **`TOKEN_ALIASES`**: palabras sueltas LatAm→ES. ~15 entradas. **Lo que tú controlas.**
- **`COMPOUND_PRESERVE`**: compuestos que NO colapsan a su cabeza. ~80 entradas. **El corazón del sistema.**
  - Conservados: `aceite de oliva`, `caldo de pollo`, `salsa de soja`, `tomate cherry`, `tomate seco`, `queso fresco`, `pan duro`, `pimiento rojo`, `pimienta negra`, `vino blanco`, `arroz basmati`, `mostaza de dijon`, `polvo de hornear`…
  - NO conservados (colapsan): `perejil fresco → perejil`, `pechuga de pollo → pollo`, `aceite de oliva virgen extra → aceite de oliva`.
- **`LEADING_QUANTIFIERS`**: "dientes de", "ramita de", "pastilla de", "hojas de"...
- **`CUT_PREFIXES`**: cortes de carne que colapsan al animal.
- **`TRAILING_PREP_WORDS`** y **`TRAILING_PREP_PHRASES`**: adjetivos/frases de preparación.
- **`FINAL_ALIAS_MAP`**: escape hatch para casos raros.

---

## 4. Resultados sobre la BD real

- **1.131 filas → 669 lemmas canónicos** (reducción del 40,8%).
- **138/138 tests unitarios OK** e idempotentes.
- **Idempotencia verificada sobre los 1.131 strings reales** de la BD.

### Top colapsos (muestra)

| Lemma | Usos | Variantes colapsadas |
|---|---|---|
| `sal` | 246 | `"de sal"`, `"sal"`, `"de sal fina"` |
| `aceite de oliva` | 217 | 6 variantes incl. `"aceite de oliva virgen extra"`, `"extra virgen"` |
| `ajo` | 210 | `"dientes de ajo"`, `"diente de ajo"`, `"de ajo en polvo"` |
| `cerdo` | 119 | 23 cortes distintos (`"solomillo de cerdo"`, `"lomo de cerdo"`, `"carne picada de cerdo"`, `"aguja de cerdo"`...) |
| `perejil` | 89 | `"perejil fresco"`, `"hojas de perejil fresco"`, `"de perejil"` |
| `cordero` | 57 | 17 cortes |

### Casos NO colapsados (correcto)

`zumo de limón`, `piel de limón` y `limón` son lemmas distintos. Idem
`tomate`, `tomate seco`, `tomate cherry`, `tomate frito`, `tomate concentrado`,
`tomate triturado`, `pure de tomate`, `salsa de tomate`.

Alexa los diferenciará — si el user quiere "tomate", solo matchea el fresco.

---

## 5. Archivos creados

```
D:\TRABAJO_FIN_GRADO_THERMOMIX\
├── normalize.py              # pipeline + diccionarios (production)
├── test_normalize.py         # 138 casos, ejecuta con: python test_normalize.py
├── search_recipes.py         # CLI de prueba: python search_recipes.py
└── _report_canonicalize.py   # diagnóstico sobre BD real (auxiliar, no production)
```

### Cómo probar todo

```bash
# 1. Tests unitarios del normalizador
python test_normalize.py

# 2. Reporte de colapsos sobre la BD real
python _report_canonicalize.py

# 3. CLI de búsqueda interactivo
python search_recipes.py
> pollo, garbanzos, cebolla
> caldo de pollo, arroz
```

---

## 6. Estado actual y próximos pasos

### Hecho ✓

- [x] Paso 1 — normalizador determinista + tests + validación contra BD real.
- [x] CLI de prueba (`search_recipes.py`) para validar matching sin tocar schema.

### Pendiente

- [ ] **Paso 2** — Migración de schema:
  - `ALTER TABLE ingredients ADD COLUMN lemma_canonical TEXT;`
  - Índice trigram: `CREATE INDEX ... USING gin (lemma_canonical gin_trgm_ops);`
  - Script `recanonicalize.py`: calcula lemma para cada fila, fusiona duplicados, actualiza `recipe_ingredients` para apuntar al ingredient_id superviviente.
  - Cambiar `UNIQUE` constraint de `name_normalized` → `lemma_canonical`.

- [ ] **Paso 3** — Integrar `canonicalize()` en `ingest.py::persist()`:
  - Dedupe por `lemma_canonical` al insertar.
  - Mantener `name_display` como texto original para UI.

- [ ] **Paso 4** — Endpoint/módulo de búsqueda para la Lambda de Alexa:
  - Normaliza input del user con la MISMA `canonicalize()`.
  - Query SQL con ranking por número de ingredientes matcheados.
  - Fallback a LIKE sobre trigram index cuando el match exacto falle.

- [ ] **Paso 5** — Deploy:
  - Replicar normalize.py en la Lambda.
  - Asegurar que la Lambda use la misma versión del normalizador (hash/versión en CI).

---

## 7. Pregunta abierta para el senior (LA QUE ME IMPORTA)

**Trade-off central sobre la capa de similitud:**

Cuando el usuario dice `"pollo"` → quiero matchear `"pechuga de pollo"`
(ya lo hago, colapsan al mismo lemma). Pero cuando dice `"tomate"`
→ NO quiero colapsar `"tomate cherry"` ni `"tomate seco"` (son
ingredientes distintos); al mismo tiempo, quiero que el user pueda
encontrarlos sin saber el nombre exacto.

Es decir: **el problema de similitud es asimétrico**. El approach
rule-based me da control pero tiene una cola larga de listas a mano.

**La pregunta:**
¿Cómo diseñar la capa de similitud? ¿Pararse en lo léxico (pg_trgm /
full-text en español con diccionario de sinónimos) y aceptar la
curación manual, o meter embeddings con pgvector — y en ese caso,
reemplazando la normalización o solo como re-ranking encima del
matching exacto?

**Lo que me interesa NO es la herramienta, sino dónde trazar la
frontera entre lo que curo a mano y lo que delego a un modelo.**

Red flags al hacer esta pregunta:
- Si el senior dice "usa pgvector" sin más → no entró al tema.
- Re-preguntar con caso concreto: *"¿'pollo' debería matchear 'caldo
  de pollo' semánticamente aunque yo haya decidido que son ingredientes
  distintos?"* — ahí ves cómo piensa sobre el trade-off precisión/recall.

---

## 8. Contexto técnico que necesitas recordar

### Entorno (ver memoria Claude)

- Python 3.14 + **`psycopg[binary]`** (asyncpg no funciona). Requiere `WindowsSelectorEventLoopPolicy`.
- Postgres en **puerto 5433** (el 5432 lo ocupa Postgres nativo de Windows).
- DSN en `.env`: `postgresql://thermomix:thermomix_local_dev@127.0.0.1:5433/thermomix` (usa `127.0.0.1` no `localhost`).
- Arrancar BD: `docker start tfg_thermomix_db` o `docker compose up -d`.

### Ingesta (`ingest.py`)

- Descubre IDs vía endpoint público `cookidoo.es/search/es-ES?context=recipes&query=X` (sin login, 20/página).
- Filtra por `raw["language"] == "es"` (el mercado Iberia mezcla ~20% PT).
- **Oversample ×1.6** para compensar descartes PT.
- Localización correcta: `country_code="es"`, `language="es-ES"`.

### Schema actual (`schema.sql`)

```sql
recipes (id, name, total_time, ..., raw_json, fetched_at)
ingredients (id, name_normalized UNIQUE, name_display)
recipe_ingredients (recipe_id, ingredient_id, description)
```

**El cambio que viene**: añadir `lemma_canonical` y hacer que esa sea la clave de dedup, no `name_normalized`.
