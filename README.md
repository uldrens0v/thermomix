# Thermovoz — Cookidoo + Alexa Skill

Trabajo de Fin de Grado (DAW). Skill de Alexa que permite al usuario dictar por voz los ingredientes que tiene en casa y recibir recetas oficiales de **Thermomix (Cookidoo)** que puede cocinar con ellos. En el mismo diálogo el usuario elige una receta y una colección de su cuenta, y la skill la guarda automáticamente (creando la colección si no existe).

## Arquitectura (versión local)

```
Alexa Skill  ──▶  AWS Lambda  ──▶  ngrok  ──▶  FastAPI (alexa_server.py)  ──▶  PostgreSQL
   (voz)         (lambda.mjs)      (túnel)        (Python, puerto 8000)        (Docker, 5433)
                                                         │
                                                         ▼
                                                Cookidoo API (escritura
                                                en cuenta del usuario)
```

## Componentes

| Archivo | Rol |
|---|---|
| `alexa_server.py` | Servidor FastAPI. Expone `/match-text`, `/save`, `/collections`, `/health`. |
| `match_engine.py` | Motor de matching por tiers (exacto / variante / derivado) + fallback `pg_trgm`. |
| `normalize.py` | Canonicalización determinista de ingredientes (singulares, compounds, modificadores). |
| `ingest.py` | Pipeline asíncrono para poblar la BD desde Cookidoo (3 fases: descubrir → descargar → persistir). |
| `lambda.mjs` | Código de la Lambda de Alexa. Multi-turno con session attributes. |
| `intents.json` | Modelo de interacción de la skill (intents + samples). |
| `schema.sql` | Esquema de la BD. Auto-aplicado por Docker en el primer arranque. |
| `edges_seed.sql` | Ontología ligera de ingredientes (variant_of / derived_from). |
| `docker-compose.yml` | Postgres 17-alpine en puerto **5433**. |
| `backup_thermomix_*.sql` | Volcado completo de la BD poblada (5.219 recetas). |

## Requisitos

- Python 3.10–3.14
- Docker Desktop
- [ngrok](https://ngrok.com/) (cuenta free vale; recomendable con subdominio reservado)
- Cuenta Thermomix/Cookidoo activa

## Puesta en marcha

### 1. Configuración

```bash
cp .env.example .env
# Edita .env con tus credenciales de Cookidoo
```

### 2. Base de datos

```bash
docker compose up -d
```

Postgres queda escuchando en `127.0.0.1:5433`. El `schema.sql` se aplica automáticamente en el primer arranque.

**Cargar el catálogo precargado** (5.219 recetas, ~19 MB):

```bash
docker exec -i tfg_thermomix_db psql -U thermomix -d thermomix < backup_thermomix_20260506_204626.sql
```

(Alternativa: ejecutar `python ingest.py` para descargar las recetas desde Cookidoo. Tarda horas.)

Cargar la ontología de edges:

```bash
docker exec -i tfg_thermomix_db psql -U thermomix -d thermomix < edges_seed.sql
```

### 3. Dependencias Python

```bash
pip install -r requirements.txt
```

> En Python 3.14 sobre Windows el servidor fuerza `WindowsSelectorEventLoopPolicy` automáticamente (psycopg async no funciona con la policy por defecto).

### 4. Servidor FastAPI

```bash
python alexa_server.py
```

Comprobación rápida:

```bash
curl http://localhost:8000/health
```

### 5. Túnel ngrok

```bash
ngrok http 8000
```

Copia la URL `https://*.ngrok-free.dev` que aparezca — la necesitas en el siguiente paso.

### 6. Skill de Alexa

1. En el **Alexa Developer Console**, crea una skill nueva (modelo Custom, Node.js 20.x).
2. **Build → JSON Editor**: pega el contenido de `intents.json`.
3. **Code**: pega el contenido de `lambda.mjs` en `index.mjs`. Actualiza las constantes `ENDPOINT_MATCH`, `ENDPOINT_SAVE`, `ENDPOINT_COLLECTIONS` con tu URL de ngrok.
4. **Build Model** y prueba desde la pestaña **Test**.

Detalles paso a paso, troubleshooting y pruebas end-to-end en **`encender.md`**.

## Endpoints del backend

| Método | Ruta | Descripción |
|---|---|---|
| `GET`  | `/health` | Health check. |
| `POST` | `/match-text` | Body `{"text": "tengo pollo y arroz", "limit": 5}`. Devuelve recetas rankeadas. |
| `GET`  | `/collections` | Lista las colecciones custom del usuario en Cookidoo. |
| `POST` | `/save` | Body `{"recipe_id": "r108828", "collection_name": "DIETA ANDRES", "create_if_missing": false}`. |

## Notas

- El `.env` **nunca se versiona**. Plantilla en `.env.example`.
- Postgres en puerto **5433** (no 5432; evita colisión con Postgres nativo de Windows).
- La BD es la única fuente de verdad: cualquier ingrediente no reconocido aterriza en la tabla `not_found`, nunca se silencia.

## Licencia

Proyecto académico (TFG). Uso educativo.
