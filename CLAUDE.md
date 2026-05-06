# Proyecto TFG Thermomix-Alexa

Asistente conversacional que permite a un usuario de Thermomix consultar por voz qué recetas oficiales de Cookidoo puede preparar con sus ingredientes, y guardarlas en una colección de su cuenta.

Pipeline: **Alexa skill → Lambda Node.js → ngrok → FastAPI (`alexa_server.py`) → Postgres**.

---

## Para entender el proyecto

Leer en este orden según lo que se vaya a hacer:

- **`DIARIO_TFG.md`** — bitácora técnica completa con todas las decisiones y problemas resueltos. Si solo se va a leer un archivo, este. Secciones más cargadas: §6 (problemas resueltos), §11 (capa de voz), §12 (escritura en Cookidoo).
- **`encender.md`** — cómo arrancar el sistema completo (Docker + uvicorn + ngrok + verificación Lambda + skill).
- **`migracion.md`** — plan de migración a AWS. Leer solo si toca tratar arquitectura cloud.
- **`Documentacion_TFG_Thermomix.pdf`** — versión "presentable" para tribunal, mismo contenido que DIARIO en formato pulido.

## Código relevante

- **`alexa_server.py`** — servidor FastAPI con `/match`, `/match-text`, `/match-and-save-text`, `/health`.
- **`match_engine.py`** — SQL de matching por tiers (1.0 exacto, 0.6 variant_of, 0.3 derived_from) + fallback `pg_trgm`.
- **`normalize.py`** — canonicalización determinista de ingredientes. Mantiene listas explícitas de compounds preservados, cuantificadores, modificadores.
- **`ingest.py`** — pipeline de ingesta en 3 fases (descubrir IDs → descargar detalles → persistir).
- **`schema.sql` + `migrate_001.sql` + `edges_seed.sql`** — esquema BD.
- **`test_cookidoo_add.py`** — script aislado para verificar la integración Cookidoo sin pasar por el server.

## Reglas del proyecto

- **Postgres en puerto 5433** (no 5432; colisión con Postgres nativo de Windows).
- **Python 3.14 en Windows**: forzar `WindowsSelectorEventLoopPolicy` para que `psycopg` async funcione.
- `asyncpg` **no funciona** en Python 3.14; usar `psycopg[binary]`.
- **La BD es la única fuente de verdad**: nada de hardcodear vocabulario de ingredientes en el modelo de Alexa, en la Lambda, ni en listas estáticas. Si un ingrediente no está en `ingredients`, debe ir a `not_found`, nunca silenciarse.
- **Acentos en mensajes de `print`/log**: ASCII puro (problemas de codificación en terminal Windows). Los datos sí van en UTF-8.
- **`.env` nunca se versiona** (está en `.gitignore`). Plantilla en `.env.example`.
- **Ngrok con subdominio reservado**: usar `ngrok http --url=underdone-snide-onstage.ngrok-free.dev 8000` para que la URL no cambie entre reinicios.
- Toda entrada de Alexa al backend va por **`AMAZON.SearchQuery`** (frase libre); la tokenización vive en `_greedy_ngram_match` del backend, no en la Lambda.

## Cómo trabajamos

- Antes de proponer cambios estructurales, **leer `DIARIO_TFG.md`**: muchas decisiones tienen razones documentadas que no son obvias del código.
- Para retomar la operativa día a día: **`encender.md`**.
- Documentar cambios significativos al final de la sesión en **`DIARIO_TFG.md`** (sección nueva o ampliación de la existente). Mantener el estilo de bitácora: decisión + justificación + observaciones.
- Si se añade un endpoint o intent, actualizar también la cabecera de docstring de `alexa_server.py` y el JSON del modelo de Alexa.
- Idioma de comunicación con el usuario: **español** (con acentos). Identificadores y código en su idioma habitual.

## Estado del sistema (snapshot 2026-05-06)

- BD: **5219 recetas, 2238 ingredientes, 62601 enlaces, 28 edges**. Todas en español, 0 huérfanos.
- Ingesta refactorizada para corridas largas: streaming fetch→persist, commits por lotes con SAVEPOINT, reintentos con backoff, re-login automático ante 401. Flags `--skip-existing` y `--batch-size`. Wrapper `ingest_nocturno.bat`. Detalles en §13 del DIARIO.
- Hallazgo §13.2: el endpoint público `cookidoo.es/search/es-ES` filtra por mercado Iberia, NO por idioma. Trae cola paneuropea (ro/en/de/pl/fr/pt/...). `VARIETY_QUERIES` ahora sesga a vocabulario hispano-específico para aflorar recetas ES no descubiertas con queries genéricas.
- Endpoint actual de pruebas: `https://underdone-snide-onstage.ngrok-free.dev`.
- Colección Cookidoo destino del guardado: `DIETA ANDRES` (hardcoded en `LISTA_ELEGIDA`).
- Latencias observadas: `/match-text` ~165 ms, `/match-and-save-text` ~700 ms (login Cookidoo cacheado tras la primera petición).
