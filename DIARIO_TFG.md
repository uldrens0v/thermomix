# Diario técnico del TFG — Integración Cookidoo + Alexa

**Autor**: Andrés Carrero Fraile
**Última actualización**: 2026-04-21

Este documento es la bitácora técnica del TFG. Recoge, en orden, las decisiones de arquitectura, los problemas encontrados y cómo se resolvieron, pensado como base para redactar la memoria final.

---

## 1. Objetivo del proyecto

Construir un sistema que permita a un usuario de Thermomix, a través de una **skill de Alexa**, decir por voz los ingredientes que tiene disponibles y recibir sugerencias de recetas oficiales de Cookidoo. Al elegir una, la skill añade automáticamente la receta a su cuenta Thermomix usando la librería `cookidoo-api`.

Componentes:

1. **Base de datos PostgreSQL** con catálogo de recetas y su normalización por ingredientes.
2. **Script de ingesta** (`ingest.py`) que descubre y descarga recetas desde Cookidoo y puebla la BD.
3. **Aplicación FastAPI** (`app.py`, desplegada en Railway) — login contra Cookidoo, gestión de colecciones del usuario (parte pre-existente del TFG).
4. **Skill de Alexa** (AWS Lambda Python, fuera de este repo) — consulta la BD por ingredientes y usa `cookidoo-api` para insertar el `recipe_id` en la cuenta Thermomix del usuario.

## 2. ¿Por qué hace falta una BD propia?

La librería `cookidoo-api` y los endpoints oficiales de Cookidoo **trabajan por ID** (ej. `r792539`, `r104887`). Una receta "Filete empanado" no se identifica por nombre, sino por su ID interno.

El SDK expone:

- `Cookidoo.get_recipe_details(id)` → detalles completos de una receta (requiere login).
- Métodos de gestión de colecciones, calendario, lista de la compra, etc.

**Lo que NO existe** en el SDK: un endpoint de *búsqueda por ingrediente*. Es decir, no puedes preguntar "dame las recetas que llevan pollo y arroz". Por eso, para que la skill pueda hacer búsqueda inversa (ingredientes → lista de IDs), necesitamos **un catálogo local** con `(recipe_id, nombre, ingredientes[])`.

La arquitectura objetivo:

```
Usuario (voz)
   │
   ▼
Alexa Skill ── AWS Lambda (Python)
                   │
                   ├── SELECT por ingrediente ────▶ PostgreSQL (catálogo local)
                   │                                        ▲
                   │                                        │ ingest.py (cron)
                   │                                        │
                   │                                        └── Cookidoo API
                   │
                   └── cookidoo-api.add_recipe(id) ─▶ Cuenta Thermomix del usuario
```

## 3. Arquitectura de datos

### Schema (`schema.sql`)

Modelo normalizado en tres tablas:

```sql
recipes (id PK, name, total_time, active_time, difficulty,
         serving_size, image_url, thumbnail_url, url,
         raw_json JSONB, fetched_at)

ingredients (id PK SERIAL, name_normalized UNIQUE, name_display)

recipe_ingredients (recipe_id FK, ingredient_id FK, description,
                    PRIMARY KEY (recipe_id, ingredient_id))
```

**Decisiones**:

- `recipes.id` es `TEXT` porque los IDs de Cookidoo son alfanuméricos (`r104887`). Clave primaria natural.
- `raw_json JSONB` guarda la respuesta original del endpoint. Así, si mañana necesitamos un campo que hoy no extraemos (p. ej. categorías, tags nutricionales), está ahí sin tener que volver a pegar a la API. Actúa como *data lake* a nivel de fila.
- **Ingredientes deduplicados**: los ingredientes se comparten entre recetas. La tabla `ingredients` es un catálogo global con una fila por ingrediente único. La forma normal se mantiene en `recipe_ingredients` (junction table).
  - `name_normalized` = minúsculas sin tildes, usado para dedupe y para el `LIKE` de la búsqueda.
  - `name_display` = forma original ("aceite de oliva virgen extra") para mostrar al usuario.
- `recipe_ingredients.description` guarda el texto libre con cantidad/unidad ("200 g", "1 diente de"). Cookidoo devuelve estas cantidades como string sin parsing, y para nuestro caso de uso (búsqueda por tenencia de ingrediente) no hace falta parsearlas.
- Índice por `ingredient_id` en la junction → permite que la Lambda resuelva rápido "qué recetas contienen X".

### Por qué no Full-Text Search (todavía)

Para los 300 primeros registros basta con `LIKE '%término%'` sobre `name_normalized`. En RDS, cuando el catálogo crezca, añadiré una extensión `pg_trgm` e índice GIN para búsquedas rápidas y tolerantes a errores tipográficos. No se hace ahora porque:

1. 300 filas cabe en memoria — `LIKE` escanea todo en milisegundos.
2. Añadir `pg_trgm` es un `CREATE EXTENSION` + `CREATE INDEX` trivial cuando sea necesario.

## 4. Infraestructura local

### Docker Compose (`docker-compose.yml`)

Postgres 17 en Alpine, levantado con:

```bash
docker compose up -d
```

Decisiones:

- **Imagen `postgres:17-alpine`**: versión moderna, imagen pequeña (~80 MB). La imagen `16` también sirvió en pruebas pero Cloudflare R2 dio problemas de conectividad el día del setup, así que se tiró de `17-alpine` que estaba ya en caché local.
- **Mapeo de puerto `5433:5432`**: el host `5432` ya está ocupado por un Postgres nativo de Windows (servicio del sistema). Docker permite bindear el mismo puerto sin error visible, pero las conexiones del *host* van al Postgres nativo (otras credenciales) → `password authentication failed` con errores muy confusos. Usando `5433` se evita la colisión por completo.
- **Auto-ejecución del schema**: `./schema.sql` se monta en `/docker-entrypoint-initdb.d/01_schema.sql`. Al crear el volumen por primera vez, Postgres ejecuta los `.sql` de ese directorio. La BD queda lista sin pasos manuales.
- **Volumen nombrado `postgres_data`**: los datos persisten entre reinicios. `docker compose down -v` los borra (útil para empezar de cero).

### Variables de entorno (`.env`)

```
COOKIDOO_EMAIL=...
COOKIDOO_PASSWORD=...
DATABASE_URL=...
```

- **`127.0.0.1` en vez de `localhost`**: en Windows, `localhost` puede resolver a IPv6 (`::1`), y Docker bindea en IPv4. Forzar `127.0.0.1` evita el problema.
- `.env` está en `.gitignore`. `.env.example` (valores placeholder) sí se versiona.

## 5. El proceso de ingesta (`ingest.py`)

Pipeline en tres fases, todas asíncronas:

```
[1] Descubrir IDs (sin login)          [2] Descargar detalles (con login)      [3] Persistir
─────────────────────────────────      ────────────────────────────────────    ──────────────
Endpoint público de búsqueda           SDK cookidoo-api + petición HTTP raw    psycopg async
cookidoo.es/search/es-ES               para filtrar idioma                     upsert + junction
```

### Fase 1 — Descubrimiento de IDs

**Hallazgo clave**: existe un endpoint **público** (sin OAuth) en `cookidoo.es` que devuelve JSON directamente:

```
GET https://cookidoo.es/search/es-ES?context=recipes&query={TERM}&page={N}
Header: Accept: application/json
```

- 20 resultados por página.
- Cada item trae: `id` (ej. `r923814`), `title`, `rating`, `publishedAt`, `image`, `totalTime`.
- `{"data": []}` cuando la paginación se agota.

No trae ingredientes ni pasos — eso sigue requiriendo login. Pero para *enumerar qué IDs existen*, es perfecto y rápido.

Se lanza en paralelo una lista de queries genéricas (`pollo`, `ternera`, `pasta`, `arroz`, `postre`, etc.) para forzar variedad en el catálogo. Cada query se pagina hasta agotar o hasta llegar a un tope (`MAX_PAGES_PER_QUERY = 10`). Se deduplica por ID y se para cuando se alcanza el `target` (con *oversample*, ver sección 6).

### Fase 2 — Descarga de detalles

Login con el SDK `cookidoo-api`:

```python
api = Cookidoo(http, CookidooConfig(
    email=email, password=password, localization=SPAIN_LOCALE))
await api.login()
```

donde:

```python
SPAIN_LOCALE = CookidooLocalizationConfig(
    country_code="es", language="es-ES",
    url="https://cookidoo.es/foundation/es-ES",
)
```

Y aquí viene una decisión **contraintuitiva pero necesaria**: en lugar de llamar a `api.get_recipe_details(id)`, hago la petición HTTP directamente (con los headers ya autenticados del SDK) para tener acceso al **JSON crudo** y así poder filtrar por idioma antes de parsear. Ver sección 6 para el porqué.

Concurrencia: 5 peticiones simultáneas (semaphore). Más que eso dispara rate limiting de Cookidoo.

### Fase 3 — Persistencia

Una única conexión async de `psycopg`, cursor reutilizado. Por cada receta:

1. `INSERT ... ON CONFLICT (id) DO UPDATE` sobre `recipes` (upsert idempotente).
2. `DELETE FROM recipe_ingredients WHERE recipe_id = X` para limpiar la junction (si se reejecuta el script).
3. Para cada ingrediente:
   - `INSERT INTO ingredients (...) ON CONFLICT (name_normalized) DO UPDATE ... RETURNING id` — upsert que devuelve el `id` del ingrediente (existente o recién creado). El `DO UPDATE SET name_normalized = EXCLUDED.name_normalized` es un no-op necesario para que `RETURNING` devuelva fila incluso cuando ya existía.
   - `INSERT INTO recipe_ingredients (recipe_id, ingredient_id, description) ON CONFLICT DO UPDATE SET description = ...`.
4. Un único `conn.commit()` al final → toda la ingesta es una transacción.

Función `normalize(text)`:

```python
nfkd = unicodedata.normalize("NFKD", text)
ascii_only = "".join(c for c in nfkd if not unicodedata.combining(c))
return ascii_only.lower().strip()
```

Suficiente para dedupe: "Aceite de Oliva" y "aceite de oliva" acaban siendo el mismo `name_normalized`.

## 6. Problemas encontrados y cómo se resolvieron

### 6.1 `asyncpg` incompatible con Python 3.14 en Windows

**Síntoma**: al llamar a `asyncpg.connect(...)`, fallaba con
`ConnectionDoesNotExistError: connection was closed in the middle of operation`,
aunque el TCP sí establecía conexión (visible en Wireshark).

**Diagnóstico**: no hay wheel precompilado de `asyncpg` 0.30 para CPython 3.14, y la 0.31 (recién publicada) compila pero rompe en runtime — algo en el handshake binario del protocolo Postgres.

**Solución**: reemplazado `asyncpg` por `psycopg[binary]==3.3.3`. `psycopg` 3 tiene API async moderna y sí trae wheel para 3.14. Pero `psycopg` async **no es compatible con `ProactorEventLoop`** (el loop por defecto en Windows desde 3.8). Hay que forzar el Selector loop:

```python
import asyncio, sys
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
```

Queda un `DeprecationWarning` en Python 3.14 (la API se retira en 3.16), pero funciona. Cuando se migre a AWS Lambda (Linux), esta línea es no-op.

### 6.2 Colisión de puertos Postgres (5432)

**Síntoma**: `psycopg.OperationalError: password authentication failed for user "thermomix"`, a pesar de que `docker exec psql` funcionaba con esas credenciales.

**Diagnóstico**: hay un **servicio Postgres nativo** instalado en la máquina Windows (PID 7316) escuchando en 5432. Docker bindea `5432:5432` sin error, pero las conexiones **desde el host** las atiende el Postgres nativo, no el contenedor. Como el Postgres nativo tiene su propia lista de roles, el usuario `thermomix` no existe allí → auth falla.

**Solución**: cambiado el mapeo a `5433:5432` en `docker-compose.yml`, y `DATABASE_URL` actualizado a `...@127.0.0.1:5433/thermomix`. No se toca el Postgres nativo (es de otro proyecto del sistema).

### 6.3 Recetas en portugués mezcladas en el mercado ES

**Síntoma**: tras poblar la BD, aparecían ingredientes como `gengibre em pó`, `carne de frango, s/ osso e s/ pele`, `cebola em pó`... claramente portugués.

**Diagnóstico**: el endpoint `GET {country}.tmmobile.vorwerk-digital.com/recipes/recipe/{language}/{id}` **no traduce el contenido** aunque `{language}` sea `es-ES`. El servidor devuelve la receta en su **idioma nativo**, dado por el campo `language` del JSON crudo (`"es"`, `"pt"`, `"de"`...). El mercado regional "Iberia" de Cookidoo agrupa España y Portugal, así que el endpoint público de búsqueda `cookidoo.es/search/...` devuelve **resultados mezclados**.

Además, al principio estaba usando la **configuración por defecto** del SDK, que es suiza:

```python
CookidooLocalizationConfig(
    country_code="ch", language="de-CH",
    url="https://cookidoo.ch/foundation/de-CH"
)
```

→ todas las URLs persistidas eran `cookidoo.ch/de-CH/...` aunque el contenido devuelto sí llegaba en español. Estéticamente malo y además dejaba pasar las PT.

**Solución** (dos cambios):

1. Pasar localización española al constructor de `Cookidoo`:

   ```python
   SPAIN_LOCALE = CookidooLocalizationConfig(
       country_code="es", language="es-ES",
       url="https://cookidoo.es/foundation/es-ES")
   ```

   Esto hace que el auth vaya a `es.tmmobile.vorwerk-digital.com` y que las URLs de recetas sean `cookidoo.es/recipes/recipe/es-ES/rXXXXX`.

2. **Filtrado por idioma en la ingesta**. Como el SDK `get_recipe_details(id)` parsea antes de exponer el campo `language`, en lugar de usarlo directamente hago la petición HTTP cruda y leo el JSON yo mismo:

   ```python
   url = f"{api.api_endpoint}/recipes/recipe/es-ES/{rid}"
   async with http.get(url, headers=api._api_headers) as r:
       raw = await r.json()
   if (raw.get("language") or "").lower() != "es":
       return ("lang", None)   # descartada
   return ("ok", cookidoo_recipe_details_from_json(raw, api.localization))
   ```

   Reutilizo el parser del propio SDK (`cookidoo_recipe_details_from_json`) para no duplicar lógica.

**Medición**: sobre un batch de 480 IDs descubiertos, 94 (~20%) venían en portugués. Se descartaron y nos quedamos con 386 ES, de las que se persisten las primeras 300. Por eso el `discover` hace **oversample de ~1.6×**: pedimos `target × 1.6` IDs para tener margen sobrado tras filtrar.

**Anécdota**: al primer intento, el login con `country_code="es"` falló con `Access token request failed due to bad request` (HTTP 400). Parecía un problema estructural con el endpoint español, pero resultó ser **rate limiting transitorio** de tanto probar localizaciones. Reintentado minutos después, funcionó sin cambios.

## 7. Estructura final del repositorio

```
TRABAJO_FIN_GRADO_THERMOMIX/
├── .env                  (NO versionado — credenciales y DATABASE_URL)
├── .env.example          (versionado — placeholder)
├── .gitignore
├── docker-compose.yml    (Postgres 17-alpine en 5433)
├── schema.sql            (3 tablas, auto-ejecutado en primera arrancada)
├── requirements.txt      (dependencias Python)
├── ingest.py             (pipeline 3 fases — este diario describe su diseño)
├── app.py                (FastAPI pre-existente — login Cookidoo + colecciones)
├── railway.json          (config despliegue Railway)
├── templates/            (Jinja2 — pantallas de la web)
├── static/               (CSS + manifest PWA)
├── DIARIO_TFG.md         (este documento)
└── README.md
```

## 8. Cómo ejecutar el proyecto desde cero

```bash
# 1. Levantar la BD
docker compose up -d

# 2. Crear .env (copiar .env.example y rellenar credenciales)
cp .env.example .env
# editar .env

# 3. Instalar dependencias
python -m pip install -r requirements.txt

# 4. Poblar el catálogo (300 recetas ES por defecto)
python ingest.py

# Prueba rápida con menos recetas:
python ingest.py --target 20
```

Para volver a un estado limpio sin destruir el volumen de Docker:

```sql
TRUNCATE recipes, ingredients, recipe_ingredients RESTART IDENTITY CASCADE;
```

Para destruirlo todo:

```bash
docker compose down -v   # borra el volumen
```

## 9. Estado actual (2026-04-21)

- BD local poblada: **300 recetas, 1131 ingredientes únicos, 4489 enlaces receta↔ingrediente**.
- Todo el contenido en español (0 filas portuguesas tras el filtro por `language`).
- URLs canónicas en `cookidoo.es/es-ES/`.
- Script de ingesta idempotente (se puede relanzar → hace `UPSERT`).

## 10. Próximos pasos

1. **Cron diario**: programar `ingest.py` para correr cada 24 h, con descubrimiento incremental (recetas publicadas en las últimas X horas, filtrando por `publishedAt` del endpoint público de búsqueda).
2. **Migración a AWS RDS**: crear instancia Postgres en RDS, `pg_dump/pg_restore` del volumen local, actualizar `DATABASE_URL` en Lambda.
3. **Función SQL / endpoint** para que la Lambda consulte "dame recetas que contengan estos N ingredientes", con scoring (más ingredientes coincidentes = más puntos).
4. **Índice `pg_trgm`** sobre `ingredients.name_normalized` cuando el catálogo supere los pocos miles de filas.
5. **Pulir la skill Alexa** (repo aparte): parseo de ingredientes desde intents, diálogo de selección de receta, llamada a `cookidoo-api` para añadir la receta a la cuenta del usuario.

---

## Apéndice A — Referencias técnicas descubiertas

**Endpoint público de búsqueda Cookidoo**:
```
GET https://cookidoo.es/search/es-ES?context=recipes&query=<TERM>&page=<N>
Header: Accept: application/json
```
Sin login. 20 resultados/página. `context=collections` y `context=articles` también existen.

**Endpoint API autenticada** (usado por el SDK):
```
POST https://es.tmmobile.vorwerk-digital.com/ciam/auth/token   (login)
GET  https://es.tmmobile.vorwerk-digital.com/recipes/recipe/es-ES/<ID>   (detalles)
```

**Client ID** (hardcoded en el SDK): `kupferwerk-client-nwot`.

**Estructura del JSON crudo de una receta** (campos clave):
- `id`, `title`, `locale`, `language`, `markets[]`
- `ingredients[]` — `title` (con preposiciones pegadas: "de aceite de oliva"), `primaryNotation`, `shoppingCategory_ref`
- `times[]` — lista con `type` en {`activeTime`, `totalTime`}
- `difficulty`, `categories[]`, `tags[]`, `nutrition`, `servingSize`

## Apéndice B — Decisiones de estilo

- Todos los ficheros Python con type hints (`from __future__ import annotations`).
- Logging por `print(...)` con prefijos `[discover]`, `[fetch]`, `[db]` para que el flujo sea legible en stdout. En el futuro se migrará a `logging` estándar cuando la ingesta corra como cron.
- `asdict(dataclass)` + `json.dumps(ensure_ascii=False)` para persistir el raw JSON con acentos.
- Mensajes de código en ASCII puro (sin tildes) para evitar problemas de codificación al imprimir en la terminal de Windows; los datos sí van en UTF-8.
