# Diario técnico del TFG — Integración Cookidoo + Alexa

**Autor**: Andrés Carrero Fraile
**Última actualización**: 2026-04-27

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

## 9. Estado actual (2026-04-27)

- BD local poblada: **2639 recetas, 1652 ingredientes únicos, 30838 enlaces receta↔ingrediente**, todas en español (filtro `language=='es'` aplicado en ingesta). 0 huérfanos en `recipe_ingredients`, 0 lemmas vacíos. Integridad referencial verificada vía `LEFT JOIN`.
- Distribución sana: media 12.6 ingredientes/receta (min 1, max 40); sólo 23 recetas con <3 ingredientes.
- 28 enlaces en `ingredient_edges` (`variant_of` / `derived_from`) que sostienen el ranking por tiers del matching.
- Script de ingesta **idempotente y robusto para corridas largas** (ver §13): commits por lotes con SAVEPOINT por receta, streaming fetch→persist, reintentos con backoff, re-login automático ante token caducado, flag `--skip-existing` para no re-bajar IDs ya persistidos.
- Skill de Alexa funcionando end-to-end en modo desarrollo: **Alexa → Lambda → ngrok → FastAPI (`alexa_server.py`) → Postgres**. Latencia observada ~165 ms por consulta.
- Integración de **escritura** con Cookidoo: endpoint `/match-and-save-text` + intent `GuardarRecetaIntent` que añaden la mejor receta encontrada a la colección `DIETA ANDRES` (hardcodeada por ahora).

## 10. Próximos pasos

1. **Cron diario incremental**: programar `ingest.py` para correr cada 24 h con descubrimiento por `publishedAt` (recetas publicadas en las últimas 48 h del endpoint público). Con `--skip-existing` y la base actual, una corrida diaria tardaría segundos. Sustituye el modo "barrer todo el catálogo" actual.
2. **Migración a AWS** (ver `migracion.md`): RDS para la BD, reemplazar uvicorn local + ngrok por un endpoint permanente (Lambda con Mangum o ECS Fargate), mover secretos a SSM/Secrets Manager.
3. **Multi-usuario real**: hoy las credenciales Cookidoo viven en `.env`. Para una skill abierta hay que sustituirlo por **OAuth account linking** y persistir los refresh tokens cifrados por `userId` de Alexa.
4. **Diálogo de selección**: en lugar de guardar siempre `results[0]`, ofrecer las N mejores ("¿guardo la primera, la segunda o la tercera?") con session attributes.
5. **Ranking por cobertura de ingredientes**: cambiar el `ORDER BY` del `_MATCH_SQL` a `matched_count DESC, score DESC` para priorizar recetas que cubran **más** ingredientes del usuario por encima de las que puntúan alto cubriendo uno solo.

## 11. Capa de voz — skill Alexa end-to-end

Sesión del 2026-04-24/25. El objetivo era pasar del CLI `search_recipes.py` a tener el pipeline completo accionable por voz, sin hardcoding del vocabulario culinario en el modelo de Alexa.

### 11.1 Servidor HTTP de pruebas (`alexa_server.py`)

Para testear la Lambda sin desplegar todavía en AWS, creé un servidor FastAPI local que expone el matching sobre HTTP y se abre a internet con **ngrok**. Alexa (skill → Lambda) hace `POST` al túnel ngrok y la Lambda recibe la respuesta JSON como si fuera una API real.

Dos endpoints, iterados en dos fases:

**`POST /match` — lista pre-troceada** (primera versión).
Recibe `{"ingredients": ["pollo", "garbanzo", ...], "limit": 20}`. Envuelve directamente `match_recipes()` del `match_engine.py`. La Lambda tenía que trocear la frase del usuario antes de llamar.

**`POST /match-text` — frase libre** (versión definitiva).
Recibe `{"text": "tengo pollo garbanzos y pimiento rojo", "limit": 3}` y devuelve los lemmas reconocidos, los no reconocidos, y las recetas rankeadas. La tokenización vive en el backend (ver 11.3).

La conexión a Postgres se abre una sola vez en el `lifespan` de FastAPI, y se cachea en memoria el set de lemmas conocidos (`SELECT lemma_canonical FROM ingredients`) para evitar golpear la BD en cada request.

Ambos endpoints imprimen en stdout el body crudo recibido, los lemmas resueltos y las recetas devueltas — equivalente al output del CLI, útil para depurar en vivo durante una invocación desde Alexa.

### 11.2 Iteración del modelo de interacción

Este fue el núcleo de la decisión de diseño. Se descartaron dos aproximaciones antes de llegar a la definitiva:

**Descartado: un único slot de tipo libre + split en la Lambda**.
La primera versión de la skill tenía un intent con un slot `consulta` sin tipo específico, y la Lambda troceaba el string por `\s+y\s+|,|\s+`. Falla con ingredientes multipalabra: "caldo de pollo" se parte en tres tokens y ninguno resuelve contra el catálogo. Además, el NLU de Alexa **se come las conjunciones**: "pollo y garbanzos" llega como `"pollo garbanzos"`, así que el split por " y " tampoco separa. Observado en la prueba real:

```
raw body: {"ingredients":["pollo garbanzos","pimiento"],"limit":3}
[trgm] 'pollo garbanzos' -> 'garbanzo'    # el trgm "salva" mapeando a garbanzo
                                           # pero se PIERDE el pollo
```

**Descartado: slot type custom con catálogo hardcodeado**.
Mejor desde el punto de vista NLU — Alexa reconoce cada ingrediente por separado, hace canonicalización de sinónimos en la capa de voz, y los entrega al backend ya limpios — pero obliga a **duplicar el catálogo de ingredientes en dos sitios**: la tabla `ingredients` de Postgres y el slot type `INGREDIENTE` del modelo Alexa. Cada vez que se añade un ingrediente a la BD habría que regenerar el slot type y hacer `Build Model`. La máxima *"la BD es la única fuente de verdad"* queda violada.

**Adoptado: `AMAZON.SearchQuery` + tokenización en el backend**.
`AMAZON.SearchQuery` es un slot built-in de Alexa que captura **texto libre arbitrario**, sin vocabulario cerrado. La frase entera del usuario ("tengo pollo garbanzos y pimiento rojo") viaja al backend como un único string, y es el servidor quien decide qué palabras son ingredientes reconocibles consultando su catálogo.

Ventajas concretas:

- Cero mantenimiento del modelo de Alexa cuando cambia la BD — añadir un ingrediente en Postgres lo hace reconocible automáticamente.
- Resuelve multipalabra ("caldo de pollo", "pimiento rojo") porque el backend usa matching greedy que prefiere compuestos largos.
- Desacoplamiento limpio: el NLU de Alexa se encarga del ASR (speech-to-text) y de identificar el intent; la **comprensión semántica del dominio culinario** vive íntegramente en el backend.

Limitación conocida de `AMAZON.SearchQuery`: requiere *carrier words* antes del slot (`"tengo {consulta}"`, `"con {consulta}"`). No puede ser la frase entera un solo slot sin acompañamiento. No es problema en la práctica: se cubren con una decena de utterances tipo `tengo/con/recetas con/qué puedo cocinar con`.

### 11.3 Tokenización greedy por n-gramas (`_greedy_ngram_match`)

El corazón del `/match-text`. Algoritmo:

1. Tokenizar el texto (minúsculas, sin tildes, solo letras y `ñ`).
2. Ventana deslizante por el array de tokens. En cada posición, probar n-gramas de tamaño decreciente desde `MAX_NGRAM=5` hasta `1`.
3. Canonicalizar cada candidato con `normalize.canonicalize()` (que ya hace singularización, preserva compuestos como "aceite de oliva", quita cortes de carne, etc.).
4. Si el lemma resultante está en el set `known_lemmas` cargado en memoria, se acepta ese n-grama, se consumen esos tokens, se avanza.
5. Si no hay match, el token suelto va a `not_found` salvo que sea una **stop word** (`y`, `e`, `con`, `tengo`, `hay`, `recetas`...). Importante: `"de"` **no** es stop word porque forma parte de compuestos preservados (`"caldo de pollo"`, `"aceite de oliva"`).

`MAX_NGRAM=5` cubre el compuesto más largo del `COMPOUND_PRESERVE` actual: `"aceite de pepita de uva"` (5 tokens).

Al preferir n-gramas más largos primero, el algoritmo absorbe los compuestos antes de caer a tokens sueltos. Ejemplo real medido:

```
text: "tengo pollo garbanzos y pimiento rojo"
tokens: ['tengo', 'pollo', 'garbanzos', 'y', 'pimiento', 'rojo']
→ 'tengo'          : stop word, descartado
→ 'pollo'          : lemma conocido
→ 'garbanzos'      : canonicalize → 'garbanzo', lemma conocido
→ 'y'              : stop word, descartado
→ 'pimiento rojo'  : 2-grama preferido al 1-grama 'pimiento', lemma conocido
matched: ['pollo', 'garbanzo', 'pimiento rojo']
not_found: []
```

Se reutiliza `match_recipes()` sobre los lemmas ya resueltos, por lo que el ranking por tiers del `match_engine.py` no cambia.

### 11.4 Lambda (Node.js ESM)

Código final en `ConsultarIntentHandler`: lee el slot `consulta` (la frase cruda), hace `fetch` al endpoint del backend con `AbortController` (timeout 5 s), parsea la respuesta y construye un `speak()` que diferencia tres casos:

1. **Nada reconocido** (`matched.length === 0`) → "no he reconocido los ingredientes X, Y, Z".
2. **Reconocido pero sin recetas** (`results.length === 0`) → "he reconocido X, Y, Z, pero no hay recetas".
3. **Resultados** → lee los 3 mejores `name` + avisa al final si algún ingrediente no se entendió.

Detalles concretos:

- **Cabecera `ngrok-skip-browser-warning: true`**. El plan free de ngrok inyecta un HTML interstitial en peticiones de navegador; esta cabecera lo evita para tráfico de API.
- **`AbortController` con 5 s**. Sin timeout explícito, una caída del túnel ngrok colgaría la Lambda hasta su timeout por defecto (3 s o 15 s), dando mensajes de error poco útiles.
- **Runtime Node 18+** — `fetch` nativo solo existe desde Node 18. Configurar el runtime en la consola Lambda.
- **SSML con `<prosody rate="85%">`** envolviendo los `speak()` para que Alexa hable algo más despacio (útil para leer nombres de receta largos).

### 11.5 Incidentes durante la sesión

**Slack de PowerShell con escape de comillas**. Las pruebas iniciales con `curl -d '{"ingredients":[...]}'` en PowerShell fallaron porque PowerShell interpreta `curl` como alias de `Invoke-WebRequest`, que no respeta el escape bash. Se documenta: usar `Invoke-RestMethod -Body '...'` o `curl.exe` (forzando el binario real).

**Túnel ngrok apuntando al puerto equivocado**. En una fase intermedia, las peticiones a la URL pública devolvían `Cannot POST /match-text` con HTML de Express. Diagnóstico vía `http://127.0.0.1:4040/api/tunnels`: el túnel estaba forwardeando a `localhost:3000` (otro proyecto Node abandonado en esa máquina), no a `localhost:8000` (el uvicorn nuevo). Se relanzó ngrok con `ngrok http --url=<dominio-reservado> 8000`.

**Dominio reservado de ngrok**. El plan free actual de ngrok permite **un subdominio estático por cuenta** (ej. `underdone-snide-onstage.ngrok-free.dev`), que se mantiene entre reinicios si se pasa con `--url=`. Sin ese flag, cada reinicio genera un subdominio nuevo, obligando a reconfigurar la URL en la Lambda. Hallazgo útil: la skill puede apuntar a un endpoint estable durante todo el desarrollo local.

### 11.6 Archivos tocados o creados

- `alexa_server.py` — nuevo. FastAPI con `/match`, `/match-text`, `/health`.
- `match_engine.py`, `normalize.py` — reutilizados sin modificar. El servidor los importa.
- Skill de Alexa (repo aparte): modelo de interacción con un solo intent `ConsultarIntent` de slot `AMAZON.SearchQuery`, y Lambda Node.js con el handler descrito.

## 12. Escritura en Cookidoo — guardar recetas en la lista del usuario

Sesión del 2026-04-25 (continuación). Hasta este punto la skill solo **leía** del catálogo. Siguiente hito: que la Lambda pueda **escribir** en la cuenta Cookidoo del usuario añadiendo la mejor receta encontrada a una colección personalizada concreta —`DIETA ANDRES`, hardcodeada por ahora—. Es el primer eslabón hacia el cierre del ciclo del producto: voz → matching → acción real sobre la cuenta Thermomix.

### 12.1 Verificación manual del SDK (`test_cookidoo_add.py`)

Antes de tocar el servidor, comprobé manualmente el flujo completo con un script aislado. Razones: (1) la API autenticada de Cookidoo es lenta y conviene aislar problemas de credenciales/red de los problemas de integración; (2) el comportamiento exacto de `cookidoo-api.add_recipes_to_custom_collection` no estaba documentado más allá del docstring del SDK.

El script hace tres cosas en orden:

1. Login con las credenciales del `.env` y la `SPAIN_LOCALE` ya usada en `ingest.py` (mercado `es`, idioma `es-ES`).
2. `api.get_custom_collections()` → lista las colecciones del usuario para localizar el `id` de `DIETA ANDRES` por nombre.
3. Si se le pasa un `recipe_id` por argumento, llama a `api.add_recipes_to_custom_collection(target.id, [rid])`.

Resultado de la prueba: la cuenta tenía 10 colecciones; `DIETA ANDRES` resolvió a `id='01JRMGX1J8M8Y3WEPGK6PZQMAT'` (los IDs son ULIDs; las colecciones más antiguas usan UUIDs `xxxx-xxxx-xxxx-xxxx-xxxx`, lo cual sugiere que Vorwerk migró el formato en algún punto). Tras añadir `r119047` (Cuscús marroquí), el SDK devuelve la **colección entera con todos los chapters y recipes**, lo que sirve como confirmación de que el cambio se persistió.

**Hallazgo del modelo de datos**: una colección Cookidoo es una jerarquía `Collection → chapters[] → recipes[]`. Las colecciones personales por defecto solo tienen un chapter sin nombre (`name=''`); el SDK abstrae esto suficientemente al añadir, pero hay que tenerlo presente si en el futuro se quieren capítulos múltiples.

### 12.2 Diseño de la integración en el backend

Tres decisiones clave:

**Login perezoso con caché por proceso**. La autenticación Cookidoo cuesta ~1.5 s (OAuth + handshake). Hacerla en cada `POST /match-and-save-text` haría inutilizable la skill (Alexa corta a los 8 s). En lugar de eso, una variable de proceso en `_conn_holder` guarda la instancia `Cookidoo` + su `aiohttp.ClientSession` tras el primer login. Las siguientes llamadas reutilizan el access token cacheado.

**Lock asíncrono para el login**. Si dos peticiones llegan simultáneas y la sesión todavía no está creada, ambas iniciarían un login concurrente. Un `asyncio.Lock` alrededor de la creación previene este caso clásico de thundering herd.

**Re-login automático en `CookidooAuthException`**. Los tokens caducan. La función `_add_recipe_to_lista` está envuelta en un `try`/`except` que, ante `CookidooAuthException`, vacía el caché vía `_drop_cookidoo()` y reintenta una sola vez. Sin reintento ilimitado: si la segunda llamada vuelve a fallar (credenciales mal, cuenta bloqueada), propagamos el error al usuario.

```python
async def _add_recipe_to_lista(recipe_id, lista):
    rid = recipe_id if recipe_id.startswith("r") else f"r{recipe_id}"

    async def _do():
        api = await _get_cookidoo()
        collections = await api.get_custom_collections()
        target = next((c for c in collections if c.name == lista), None)
        if target is None:
            raise RuntimeError(f"Colección '{lista}' no encontrada")
        await api.add_recipes_to_custom_collection(target.id, [rid])
        return {"collection_id": target.id, "collection_name": target.name, "recipe_id": rid}

    try:
        return await _do()
    except CookidooAuthException:
        await _drop_cookidoo()
        return await _do()
```

### 12.3 Refactor del endpoint y el nuevo `/match-and-save-text`

`/match-text` y el endpoint nuevo comparten ~80 líneas de lógica (tokenización, dedupe, llamada a `match_recipes`, construcción de respuesta). En lugar de duplicarlo, extraje una función interna `_run_match_text(req, raw, client, route) -> (response_dict, results_list)` que ambos endpoints invocan. La función devuelve el dict listo para serializar **y** la lista de `MatchResult` originales: el primer endpoint solo usa la primera salida, el segundo usa también `results[0]` para decidir qué guardar.

`/match-and-save-text` añade encima de `_run_match_text`:

```python
if not results:
    response["saved"] = None
    response["save_error"] = "no_results"
    return response

best = results[0]
try:
    info_save = await _add_recipe_to_lista(best.recipe_id, LISTA_ELEGIDA)
    response["saved"] = {
        "recipe_id": best.recipe_id,
        "recipe_name": best.name,
        "collection_name": info_save["collection_name"],
        "collection_id": info_save["collection_id"],
    }
    response["save_error"] = None
except (CookidooRequestException, RuntimeError) as e:
    response["saved"] = None
    response["save_error"] = str(e)
```

Política de respuesta: **siempre devolver el bloque `query` y `results`** aunque el guardado falle. Así la Lambda puede comunicar al usuario "encontré X pero no pude guardar" en lugar de un genérico "error". Los campos `saved` y `save_error` son mutuamente excluyentes —uno de los dos es `null`—.

### 12.4 Modelo de Alexa — nuevo intent `GuardarRecetaIntent`

Mismo patrón que `ConsultarIntent`: un único slot `consulta` de tipo `AMAZON.SearchQuery` y carrier words explícitas. La diferencia está en el verbo:

```json
{
    "name": "GuardarRecetaIntent",
    "slots": [
        { "name": "consulta", "type": "AMAZON.SearchQuery" }
    ],
    "samples": [
        "guarda una receta con {consulta}",
        "guárdame una receta con {consulta}",
        "añade a la lista una receta con {consulta}",
        "agrega una receta con {consulta}",
        "apunta una receta con {consulta}",
        "tengo {consulta} guarda una receta"
    ]
}
```

Decisión deliberada: **dos intents separados** (`Consultar` vs `Guardar`) en lugar de uno con un slot `accion`. El razonamiento es que el verbo es la señal más fuerte para el NLU y forzarlo a desambiguar entre acciones distintas con dos modelos separados produce mejor reconocimiento que un único modelo con un slot opcional.

### 12.5 Lambda Node.js — refactor para reutilizar el cliente HTTP

Con dos endpoints distintos, extraje la llamada `fetch` a una función `callBackend(url, consulta)` con `AbortController` (timeout 8 s, márgen de 1 s frente al timeout de Alexa). Cada handler de intent solo decide la URL y compone el `speak()` final. El nuevo handler `GuardarRecetaIntentHandler` hace:

1. Lee el slot `consulta`.
2. Llama a `callBackend(ENDPOINT_SAVE, consulta)`.
3. Si `saved` está presente: `speak(`He guardado la receta ${recipe_name} en tu lista ${collection_name}.`)`.
4. Si no hay `results`: `speak("No he encontrado ninguna receta con esos ingredientes")`.
5. Si hay `results` pero `save_error`: `speak(`He encontrado recetas pero no he podido guardarlas. ${save_error}`)`.

### 12.6 Plan de prueba ejecutado

1. **Verificación aislada** del SDK con `test_cookidoo_add.py r119047` → 200 OK, receta visible en `cookidoo.es` dentro de `DIETA ANDRES`.
2. **Verificación HTTP** local (PowerShell):
   ```powershell
   Invoke-RestMethod -Uri http://localhost:8000/match-and-save-text -Method Post `
       -ContentType 'application/json' -Body '{"text":"tengo pollo y arroz","limit":3}'
   ```
   El campo `saved` confirma `{recipe_id, recipe_name, collection_name="DIETA ANDRES", collection_id}`.
3. **Verificación end-to-end por voz** desde el simulador Alexa: *"abre mi thermomix; guarda una receta con pollo y arroz"* → respuesta sintetizada confirma el guardado y la receta aparece en la cuenta Cookidoo del usuario.

### 12.7 Limitaciones conocidas y deuda técnica

- **Hardcoding de `LISTA_ELEGIDA = "DIETA ANDRES"`**: deliberado y temporal. El siguiente paso natural es derivar la colección destino del usuario que invoca la skill (account linking + persistent attributes con preferencia de colección por defecto).
- **Credenciales Cookidoo en `.env` del servidor**: hoy todos los usuarios de la skill compartirían la misma cuenta Thermomix. Solo es válido como demo para un único usuario (yo). Producción requiere OAuth account linking.
- **Caché de sesión por proceso, no por usuario**: hoy es trivial (un solo usuario), pero al añadir multi-usuario habrá que indexar el caché por `userId` de Alexa.
- **Re-login solo ante `CookidooAuthException`**: si el SDK lanza otra excepción —p. ej. error de red transitorio— no se reintenta. Probablemente OK porque Alexa cortará la sesión y el usuario reintentará por voz, pero conviene observar logs si aparece en producción.
- **No hay desambiguación**: siempre se guarda `results[0]`. Si el ranking produce empates, Alexa guarda la primera arbitrariamente. La opción de diálogo de selección queda como trabajo futuro en sección 10.

### 12.8 Archivos tocados o creados

- `test_cookidoo_add.py` — nuevo. Script de verificación manual del SDK Cookidoo, ejecutable independientemente del servidor.
- `alexa_server.py` — modificado. Añadidos `LISTA_ELEGIDA`, helpers `_get_cookidoo`/`_drop_cookidoo`/`_add_recipe_to_lista`, refactor común `_run_match_text`, endpoint nuevo `/match-and-save-text`.
- Skill Alexa: modelo de interacción con `GuardarRecetaIntent` añadido; Lambda con `GuardarRecetaIntentHandler` y refactor `callBackend`.

## 13. Ingesta robusta para corridas largas

Sesión del 2026-04-27. Punto de partida: la BD tenía 2453 recetas tras una corrida previa. El objetivo era poder dejar `ingest.py` corriendo toda la noche sin riesgo de perder trabajo y, de paso, descubrir hasta dónde se podía empujar el catálogo. Lo que parecía un cambio menor (commits por lotes) destapó un hallazgo importante sobre cómo Cookidoo segmenta su contenido por mercado.

### 13.1 Refactor del pipeline de ingesta

Cinco cambios en `ingest.py` para que una corrida larga sea segura:

**Commits por lotes**. La versión original hacía un único `conn.commit()` al final de toda la persistencia: si la corrida fallaba a las 5 h, se perdía todo lo descargado. Se reemplaza `persist(...)` por `persist_one(cur, r)` (una receta) + `persist_batch(conn, batch)` (un lote, con `commit` al final). El tamaño de lote es configurable por `--batch-size` (default 25).

**SAVEPOINT por receta**. Dentro de un lote, cada receta se persiste entre `SAVEPOINT` y `RELEASE SAVEPOINT`. Si una receta concreta da error de persistencia (un ingrediente con caracteres raros, un campo que no encaja), sólo se hace `ROLLBACK TO SAVEPOINT` de esa fila y el resto del lote se commitea sin contagio. Antes, una receta podrida abortaba la transacción entera.

**Streaming fetch→persist**. La versión original acumulaba TODOS los detalles en memoria antes de persistir. Reemplazada por `fetch_and_persist_streaming(...)` que abre conexión Postgres + login Cookidoo, lanza las tareas de fetch y, con `as_completed`, va volcando recetas a un buffer; cuando el buffer llega a `batch_size`, se persiste y commitea. Beneficios: (1) la BD se va llenando progresivamente —si miras `SELECT COUNT(*)` mientras corre, ves el número subir—; (2) no hay pico de RAM con 5000 dataclasses vivos.

**Reintentos con backoff**. `fetch_one_detail` ahora distingue cuatro casos sobre la respuesta HTTP:

- `200` → procesa normal.
- `401` → token caducado: re-login serializado por un `asyncio.Lock` (para que múltiples 401 concurrentes no disparen N logins paralelos) y reintenta sin contar como retry "duro".
- `429 / 5xx` → backoff exponencial con jitter (4 s · 3^attempt · [0.7, 1.3]) hasta `FETCH_MAX_RETRIES=3`.
- otros 4xx → error definitivo, no reintenta.

Crítico para corridas nocturnas: sin re-login automático, en cuanto el access token cacheado caducaba (suele rondar la hora) todas las peticiones empezaban a fallar y la corrida se desangraba en errores hasta el final.

**`--skip-existing`**. Tras descubrir IDs, hace `SELECT id FROM recipes` y filtra los que ya están. Evita re-descargar lo que ya tienes —importante porque el rate limiting de Cookidoo es lo más caro del pipeline—.

### 13.2 Hallazgo: el endpoint público no filtra por idioma, sólo por mercado

La primera corrida nocturna (`ingest_nocturno.bat 3000 --skip-existing`) descubrió 4800 IDs, filtró los 2453 ya en BD, intentó descargar los 2347 restantes y persistió **0**. El log marcaba `pt_skip=2466`, `errors=0`. A primera vista parecía que el filtro de idioma estaba roto; investigándolo, era al revés: el filtro funciona perfectamente y todos los IDs nuevos eran efectivamente no-españoles.

Sondeo manual sobre 50 IDs descubiertos vía `cookidoo.es/search/es-ES?context=recipes&query=…`:

| Idioma | n  | %    |
|--------|----|------|
| ro     | 16 | 32 % |
| en     |  8 | 16 % |
| de     |  7 | 14 % |
| pl     |  7 | 14 % |
| **es** |  **5** | **10 %** |
| fr     |  3 |  6 % |
| pt     |  2 |  4 % |
| it     |  1 |  2 % |
| tr     |  1 |  2 % |

El endpoint público "es-ES" filtra por **mercado Iberia**, no por idioma. Vorwerk agrupa Iberia + cola paneuropea de la plataforma, así que ese mercado contiene recetas publicadas en cualquier idioma — sólo que las primeras páginas de cada query, mejor rankeadas, suelen ser locales (ES). Esto contradice ligeramente la hipótesis original de la §6.3 (el problema descrito allí era PT/ES por ser un mercado regional Iberia; resulta que el rango es mucho más amplio cuando se rasca más profundo).

**Implicación**: las 2453 ES iniciales representan probablemente casi todo el catálogo español alcanzable con la lista de queries genéricas (`pollo`, `pasta`, `chocolate`, …). Para descubrir ES adicionales hay que sesgar la búsqueda hacia vocabulario que sólo afloran las recetas españolas.

### 13.3 Nueva lista de queries con sesgo hispano

`VARIETY_QUERIES` reescrita de 30 → ~240 términos, dando peso fuerte a vocabulario hispano-específico que difícilmente pertenece al catálogo de otros mercados:

- **Platos típicos**: `gazpacho`, `salmorejo`, `ajoblanco`, `pisto`, `migas`, `gachas`, `fabada`, `marmitako`, `txangurro`, `calçots`, `escalivada`, `samfaina`, `cocido`, `cocido madrileño`, `olla podrida`, `rabo de toro`, `callos a la madrileña`, `pollo al chilindrón`, `pollo en pepitoria`, `pulpo a la gallega`, `lacón con grelos`, `caldo gallego`, `ensaimada`, `crema catalana`, …
- **Productos**: `chorizo`, `morcilla`, `jamón`, `solomillo`, `secreto`, `presa`, `panceta`, `pimentón`, `azafrán`, `ñoras`, …
- **Pescado/marisco peninsular**: `rape`, `lubina`, `dorada`, `boquerones`, `anchoas`, `pulpo`, `mejillones`, `almejas`, `navajas`, `berberechos`, `centollo`, `nécora`, `percebes`, `chipirones`, `vieiras`, …
- **Postres**: `torrija`, `polvorón`, `mantecado`, `turrón`, `roscón`, `pestiño`, `borrachuelo`, `tocino de cielo`, `buñuelo`, `churro`, `filloa`, `casadiella`, …
- **Salsas y técnicas**: `mojo picón`, `salsa romesco`, `salsa vizcaína`, `sofrito`, `picada`, `escabeche`, `adobo`, `salazón`, …
- **Regiones**: `andaluz`, `valenciano`, `catalán`, `vasco`, `gallego`, `asturiano`, `manchego`, `murciano`, `riojano`, …

Y el `oversample` cambia de **×1.6 → ×4**, porque con la nueva lista esperamos ~50 % ES nuevos en lo descubierto (vs 80 % de la primera ingesta cuando el catálogo estaba vacío). El oversample se calcula a partir de `--target` y el truncamiento `details[:target]` se elimina: en streaming persistimos todos los ES que aparezcan, sin tope superior — `--target` actúa sólo como dimensionado del descubrimiento.

### 13.4 Validación empírica

Sondeo controlado con 10 queries hispanas en 2 páginas cada una: 178 IDs nuevos, 60 sondeados → **48 % ES** vs 10 % con queries genéricas. Confirmado el sesgo.

Corrida real con `--target 100 --skip-existing`:

```
[discover] target=400 recetas, queries=243
[discover] final: 304 IDs unicos
[discover] skip-existing: 304 -> 304 IDs nuevos (2453 ya en BD)
[fetch] login OK. Pipeline streaming: 304 IDs, fetch_concurrency=5, batch_size=25
[fetch] 25/304   ok=17  pt=8   err=0  persisted=0   rate=41.1/s
[db] commit OK: +25 recetas, +261 links
...
[fetch] 304/304  ok=186 pt=118 err=0  persisted=175 rate=79.6/s
[db] commit OK: +11 recetas, +150 links
OK: persistidas=186  ok_fetch=186  pt_skip=118  errors=0  tiempo=0.1 min
```

Ratio efectivo ES = 186/304 = **61 %**, incluso mejor que el sondeo. Commits por lotes visibles cada 25 recetas. La BD subió de 2453 → 2639. Tiempo total: 6 segundos.

### 13.5 Script de arranque para corrida nocturna

`ingest_nocturno.bat` envuelve la invocación con tres comodidades:

1. **Verifica/arranca Postgres**: si Docker no tiene el contenedor corriendo, hace `docker compose up -d` antes de seguir.
2. **Log con timestamp**: redirige stdout+stderr a `logs/ingest_YYYYMMDD_HHMM.log` vía PowerShell `Tee-Object`, así la consola sigue mostrando progreso en vivo y queda archivo persistente para post-mortem.
3. **Argumento opcional de target**: `ingest_nocturno.bat` usa 3000 por defecto, `ingest_nocturno.bat 5000` lo sobreescribe.

Lanza siempre con `--skip-existing --batch-size 25`. El `python -u` (unbuffered) es importante para que `Tee-Object` reciba las líneas según se generan, no en bloques al cerrar el proceso.

### 13.6 Limitaciones conocidas

- **Techo natural del catálogo ES**: con la lista hispana actual, la curva de descubrimiento se aplana al acercarse a ~3000–4000 recetas. No existe magia; Cookidoo no tiene infinitas recetas españolas. El primer indicador de saturación es ver `+0 nuevos` en muchas queries seguidas en la fase `[discover]`.
- **Rate limiting de la búsqueda pública**: el endpoint `/search` no requiere login, pero pedir 240 queries × 30 páginas a ratio agresivo podría llamar la atención. La concurrencia (`DISCOVER_CONCURRENCY=3`) sigue siendo conservadora; en las pruebas no se observó throttling, pero conviene no subirla.
- **Tareas pendientes al cortar discover**: cuando `discover_recipe_ids` alcanza el `target` y rompe el bucle, las tareas `discover_query` aún en vuelo lanzan `RuntimeError('Session is closed')` al cerrarse el `aiohttp.ClientSession`. El error es benigno (sólo aparece en logs, no afecta a los IDs ya recogidos), pero ensucia la salida. Limpiar esto requeriría cancelar las tasks explícitamente antes de salir del `async with`; queda como deuda técnica menor.

### 13.7 Archivos tocados o creados

- `ingest.py` — refactor profundo: `persist_one`/`persist_batch`, `fetch_and_persist_streaming`, reintentos con backoff y re-login en `fetch_one_detail`, `fetch_existing_ids`, flags `--skip-existing` y `--batch-size`, `VARIETY_QUERIES` reescrita, `oversample` de 1.6× a 4×, `MAX_PAGES_PER_QUERY` de 10 a 30, constantes `FETCH_MAX_RETRIES`/`FETCH_BACKOFF_BASE`/`PERSIST_BATCH_SIZE_DEFAULT`.
- `ingest_nocturno.bat` — nuevo. Wrapper que comprueba Postgres, lanza `python -u ingest.py --target X --skip-existing --batch-size 25` y volca log con timestamp a `logs/`.

---

## 14. Flujo conversacional multi-turno con selección de receta y colección

Sesión del 2026-05-07. Punto de partida: el flujo era completamente one-shot — la Lambda llamaba a `/match-and-save-text`, guardaba siempre `results[0]` en la colección `"DIETA ANDRES"` hardcoded, y terminaba la sesión. La deuda técnica estaba reconocida en §10 y §12.7. Esta sección cierra esa deuda.

### 14.1 Motivación y objetivo

El flujo anterior tenía dos problemas estructurales:

- **Sin elección de receta**: Alexa devolvía las mejores recetas pero guardaba la primera sin preguntar al usuario cuál quería.
- **Colección fija**: la constante `LISTA_ELEGIDA = "DIETA ANDRES"` hardcodeada en el servidor hacía imposible que el usuario eligiera dónde guardar la receta.

El flujo nuevo es completamente multi-turno:

1. Usuario dicta ingredientes → Alexa encuentra y **lee hasta 5 recetas con su número ordinal**.
2. Usuario elige por ordinal ("la segunda") → Alexa pregunta en qué colección guardarla.
3. Si la colección existe (match normalizado) → Alexa guarda y confirma.
4. Si la colección **no existe** → Alexa lista todas las colecciones del usuario y ofrece crearla con ese nombre.
5. Si el usuario dice "sí" → Alexa crea la colección y guarda dentro.
6. Si el usuario dice "no" o da otro nombre → vuelve al paso 3 (loop).
7. `AMAZON.CancelIntent` / `AMAZON.StopIntent` en cualquier turno → limpia el estado y cierra.

### 14.2 Nuevos endpoints del backend

El backend (`alexa_server.py`) se mantiene **stateless por petición**. El estado conversacional vive íntegramente en los session attributes de la Lambda.

**`GET /collections`** — nuevo. Devuelve todas las colecciones custom del usuario:

```json
{
  "collections": [
    {"id": "01JRMGX1J8M8Y3WEPGK6PZQMAT", "name": "DIETA ANDRES"},
    ...
  ]
}
```

Reutiliza `_get_cookidoo()` (login cacheado); latencia despreciable a partir del segundo turno (~300 ms). En pruebas devolvió las 10 colecciones de la cuenta.

**`POST /save`** — rediseñado. Antes: `{recipe_id}` → guardaba en `LISTA_ELEGIDA`. Ahora:

```json
{
  "recipe_id": "r108828",
  "collection_name": "dieta andres",
  "create_if_missing": false
}
```

Respuesta si la colección existe:

```json
{"saved": {"collection_id": "...", "collection_name": "DIETA ANDRES", "recipe_id": "r108828"}, "save_error": null, "available_collections": null}
```

Respuesta si la colección **no existe** (`create_if_missing=false`):

```json
{"saved": null, "save_error": "collection_not_found", "available_collections": [{"id": "...", "name": "..."}, ...]}
```

El campo `available_collections` evita un round-trip extra: la Lambda recibe en el mismo response la lista para leérsela al usuario.

Si `create_if_missing=true` y la colección no existe, el backend llama a `api.add_custom_collection(name)` del SDK (verificado que existe en `cookidoo_api 0.16.0`) y luego añade la receta. Verificado en pruebas: la colección aparece en Cookidoo con el ULID asignado.

### 14.3 Decisión: match normalizado de nombre de colección

El ASR de Alexa devuelve siempre texto en minúsculas, y los nombres de colección en Cookidoo pueden tener mayúsculas (`"DIETA ANDRES"`, `"TEST WEBAPP"`). Comparar literalmente rompería siempre.

Solución: helper `_norm_collection_name(s)` en `alexa_server.py` que aplica `NFKD` + elimina diacríticos + `.lower().strip()`. La búsqueda itera las colecciones comparando `_norm_collection_name(c.name) == _norm_collection_name(collection_name)`. Verificado en prueba: `"dieta andres"` resuelve correctamente a `"DIETA ANDRES"`.

### 14.4 Refactor interno del backend

- **Eliminada** la constante `LISTA_ELEGIDA`. Sustituida por `_LEGACY_LISTA = "DIETA ANDRES"` usada únicamente en el endpoint legacy `/match-and-save-text` (mantenido para retrocompatibilidad durante la transición).
- **Nueva excepción `CollectionNotFound`**: lleva el nombre propuesto y la lista de colecciones disponibles, para que el endpoint las incluya en el mismo response sin un segundo viaje.
- **`_add_recipe_to_lista`** renombrada a **`_add_recipe_to_collection`** con firma ampliada:
  ```python
  async def _add_recipe_to_collection(recipe_id, collection_name, create_if_missing=False)
  ```
  El wrapper `_add_recipe_to_lista` llama a la nueva función con `create_if_missing=False` para no romper `/match-and-save-text`.
- **`SaveRequest`** (modelo Pydantic) ampliado con `collection_name: str` y `create_if_missing: bool = False`.

### 14.5 Flujo multi-turno en la Lambda (`lambda.mjs`)

La Lambda pasó de one-shot a multi-turno usando session attributes del SDK de Alexa (`handlerInput.attributesManager`). El estado entre turnos:

| atributo | cuándo se setea | contenido |
|---|---|---|
| `pendingResults` | tras `ConsultarIntent` | `[{recipe_id, name}]` top-5 |
| `pendingRecipeId` | tras `ElegirRecetaIntent` | ID de la receta elegida |
| `pendingRecipeName` | tras `ElegirRecetaIntent` | nombre para confirmar por voz |
| `awaitingCollection` | tras `ElegirRecetaIntent` | `true` mientras espera nombre de colección |
| `pendingCollectionName` | tras colección no encontrada | nombre propuesto, por si el usuario confirma creación |
| `awaitingCreateConfirm` | tras colección no encontrada | `true` mientras espera `AMAZON.YesIntent`/`NoIntent` |

Handlers nuevos añadidos en `lambda.mjs`:

- **`ConsultarIntentHandler`** — modificado. Antes: leía top-3 y cerraba sesión. Ahora: pide `limit: 5`, guarda en `pendingResults`, lee cada receta con su ordinal ("La primera, X. La segunda, Y…") y deja la sesión abierta con `.reprompt(...)`.
- **`ElegirRecetaIntentHandler`** — nuevo. Slot `numero` tipo `AMAZON.NUMBER`. Solo actúa si hay `pendingResults`. Guarda `pendingRecipeId`/`pendingRecipeName`, marca `awaitingCollection=true`, pregunta colección.
- **`ElegirColeccionIntentHandler`** — nuevo. Slot `coleccion` tipo `AMAZON.SearchQuery` (mantiene la decisión de §11.2 de no usar slot types custom). Solo actúa si `awaitingCollection`. Llama a `POST /save` con `create_if_missing: false`. Según la respuesta, confirma el guardado o lista las colecciones disponibles y ofrece crear.
- **`YesIntentHandler`** — nuevo. Solo actúa si `awaitingCreateConfirm`. Llama a `POST /save` con `create_if_missing: true`.
- **`NoIntentHandler`** — nuevo. Solo actúa si `awaitingCreateConfirm`. Limpia el nombre propuesto y vuelve a pedir colección.
- **`CancelOrStopIntentHandler`** — nuevo. Cubre `AMAZON.CancelIntent` y `AMAZON.StopIntent`. Limpia todo el estado y cierra sesión.

La función `callBackend` se generalizó para aceptar un `body` arbitrario (antes hardcodeaba `{text, limit: 3}`). El endpoint `ENDPOINT_SAVE` apunta ahora a `/save` (antes a `/match-and-save-text`).

Orden de registro en `addRequestHandlers`: `LaunchRequest → ConsultarIntent → ElegirRecetaIntent → ElegirColeccionIntent → YesIntent → NoIntent → CancelOrStop → Fallback → SessionEnded`. El orden importa: `Yes/No/Cancel` deben declararse antes de `Fallback` para que no los absorba.

### 14.6 Intents que hay que añadir en el modelo Alexa

El modelo JSON de la skill (consola Alexa Developer) debe incluir:

**`ElegirRecetaIntent`** con slot `numero` (`AMAZON.NUMBER`):
- Samples: `"la {numero}"`, `"la receta {numero}"`, `"quiero la {numero}"`, `"elijo la {numero}"`, `"la número {numero}"`.

**`ElegirColeccionIntent`** con slot `coleccion` (`AMAZON.SearchQuery`):
- Samples: `"en {coleccion}"`, `"guárdala en {coleccion}"`, `"colección {coleccion}"`, `"en la colección {coleccion}"`, `"en la lista {coleccion}"`.

Built-ins a activar si no estaban: `AMAZON.YesIntent`, `AMAZON.NoIntent`, `AMAZON.CancelIntent`, `AMAZON.StopIntent`.

### 14.7 Verificación de endpoints (2026-05-07)

Pruebas ejecutadas contra el servidor en `localhost:8000` con la BD en Docker (5433):

| Caso | Request | Resultado |
|---|---|---|
| Listar colecciones | `GET /collections` | ✅ 10 colecciones devueltas |
| Guardar con nombre exacto | `POST /save {"collection_name":"DIETA ANDRES"}` | ✅ `saved` relleno |
| Guardar normalizado | `POST /save {"collection_name":"dieta andres"}` | ✅ resuelve a `DIETA ANDRES` |
| Colección inexistente | `POST /save {"collection_name":"inventada","create_if_missing":false}` | ✅ `save_error="collection_not_found"` + lista 10 colecciones |
| Crear y guardar | `POST /save {"collection_name":"coleccion test claude","create_if_missing":true}` | ✅ crea colección (ULID nuevo), guarda receta |
| Verificar creación | `GET /collections` (tras crear) | ✅ 11 colecciones |

Latencias observadas similares a las de §12.6: `/match-text` ~165 ms, `/save` ~700 ms con login cacheado.

Nota: la colección `"coleccion test claude"` creada durante las pruebas debe borrarse manualmente desde la web de Cookidoo (no se expone `remove_custom_collection` en el servidor).

### 14.8 Archivos tocados

- `alexa_server.py` — eliminada `LISTA_ELEGIDA`; añadidos `_norm_collection_name`, `CollectionNotFound`, `_add_recipe_to_collection`; ampliado `SaveRequest`; reescrito `POST /save`; nuevo `GET /collections`; docstring de cabecera actualizado.
- `lambda.mjs` — `callBackend` generalizado; `ConsultarIntentHandler` modificado; añadidos `ElegirRecetaIntentHandler`, `ElegirColeccionIntentHandler`, `YesIntentHandler`, `NoIntentHandler`, `CancelOrStopIntentHandler`; `ENDPOINT_SAVE` apunta a `/save`.
- Modelo Alexa (consola Developer, fuera de este repo): pendiente añadir `ElegirRecetaIntent`, `ElegirColeccionIntent` y activar built-ins `Yes/No/Cancel/Stop`.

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
