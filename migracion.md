# Plan de migración a AWS

**Autor**: Andrés Carrero Fraile
**Fecha**: 2026-04-25 — actualizado 2026-05-08

Este documento describe cómo pasar el proyecto del estado actual (BD en Docker local, FastAPI en uvicorn, túnel ngrok) a una arquitectura totalmente en AWS, apta para producción y para entregar como parte del TFG.

---

## 0. Decisiones fijas para esta migración (leer primero)

- **Sin NAT Gateway**: se opta por RDS con `Publicly accessible = Yes` + Security Group restrictivo. Ahorra ~32 €/mes. Válido para TFG; documentar como decisión deliberada en la memoria.
- **Sin ECS Fargate**: el backend va como Lambda + Mangum. Cold start asumible (~800 ms).
- **`ingest.py` se lanza manualmente desde el PC**: sin NAT, la Lambda de ingesta no puede salir a internet para llamar a Cookidoo. EventBridge queda para una segunda fase si se añade NAT.
- **Secretos en SSM Parameter Store**: gratis. No Secrets Manager.
- **Coste estimado total**: ~15 €/mes (solo RDS t4g.micro).

---

## 1. Arquitectura objetivo

```
                   ┌─────────────────┐
Usuario (voz) ───▶ │  Alexa Skill    │
                   └────────┬────────┘
                            │ JSON request
                            ▼
                   ┌─────────────────┐
                   │  AWS Lambda     │  (Node.js 20 — el handler actual)
                   │  (skill handler)│
                   └────────┬────────┘
                            │ HTTPS POST /match-text
                            ▼
                   ┌─────────────────┐
                   │  API Gateway    │  (HTTP API, endpoint público)
                   └────────┬────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │  Lambda "backend"│ (Python 3.12 — FastAPI via Mangum)
                   │  o ECS Fargate  │
                   └────────┬────────┘
                            │ psycopg
                            ▼
                   ┌─────────────────┐
                   │  RDS Postgres   │ (t4g.micro, Single-AZ)
                   └─────────────────┘

           ┌──────────────────────────────┐
           │  EventBridge (cron diario)   │──▶ Lambda "ingest" ─▶ Cookidoo API + RDS
           └──────────────────────────────┘

           ┌──────────────────────────────┐
           │  Secrets Manager / SSM       │ ← DATABASE_URL, COOKIDOO_*
           └──────────────────────────────┘
```

Lo que **desaparece**: Docker local, uvicorn, ngrok, `.env` en disco.

Lo que **se mantiene igual**: código de `match_engine.py`, `normalize.py`, `alexa_server.py`, el handler de la skill, `ingest.py`. Solo cambia dónde se ejecuta y de dónde lee la config.

---

## 2. Componentes por orden de migración

### 2.1 Base de datos — RDS Postgres

**Por qué RDS y no Aurora Serverless v2**: para 300–10 000 recetas una instancia `t4g.micro` (Graviton, ARM) cuesta ~13 €/mes con Single-AZ. Aurora Serverless v2 tiene un ACU mínimo facturable que sale más caro para carga baja.

**Pasos concretos**:

1. **Crear la instancia** en la consola RDS o con Terraform:
   - Engine: PostgreSQL 17.
   - Instance class: `db.t4g.micro` (1 vCPU, 1 GB).
   - Storage: 20 GB gp3 con auto-scaling hasta 100 GB.
   - Single-AZ para el TFG. En producción real se pondría Multi-AZ.
   - En VPC pública con `Publicly accessible = Yes` **solo** para la migración inicial; después se pone a No y se accede solo desde Lambda/Fargate vía VPC.
   - Security group que permita `5432` desde tu IP (migración) + desde el SG de la Lambda (runtime).

2. **Habilitar `pg_trgm`** (obligatorio — `match_engine.py` lo usa):
   ```sql
   CREATE EXTENSION IF NOT EXISTS pg_trgm;
   ```

3. **Aplicar el schema**:
   ```bash
   psql "postgresql://<usuario>:<pass>@<endpoint>:5432/postgres" -f schema.sql
   psql ... -f migrate_001.sql
   psql ... -f edges_seed.sql
   ```

4. **Migrar los datos del local**. Opción más simple: `pg_dump` del contenedor local y `pg_restore` en RDS.
   ```bash
   # dump del local (puerto 5433 — ver sección 6.2 del DIARIO)
   pg_dump -h 127.0.0.1 -p 5433 -U thermomix -Fc thermomix > thermomix.dump

   # restore en RDS
   pg_restore -h <rds-endpoint> -U <usuario> -d thermomix -Fc thermomix.dump
   ```
   Comprobar que `SELECT COUNT(*) FROM recipes` coincide con el local.

5. **Guardar la `DATABASE_URL` en Secrets Manager** (ver 2.6). No dejarla en variables de entorno en texto claro.

### 2.2 Backend HTTP — dos opciones

El servidor actual (`alexa_server.py`) es FastAPI + uvicorn. Dos caminos razonables para AWS:

#### Opción A — Lambda + Mangum (la elegida)

[Mangum](https://mangum.io) envuelve una ASGI app (FastAPI) para que corra como handler Lambda. La Lambda se pone detrás de API Gateway y el resto del código no cambia.

Ya añadido a `alexa_server.py` (al final del archivo):

```python
from mangum import Mangum
handler = Mangum(app)   # entry point para Lambda
```

Y en `requirements.txt`: `mangum==0.19.0`.

En AWS la Lambda debe tener:
- **Handler**: `alexa_server.handler`
- **Runtime**: Python 3.12 (Lambda no tiene Python 3.14; el código es compatible)
- **Timeout**: 30 segundos (el login de Cookidoo puede tardar ~1.5 s + la query)
- **Memoria**: 256 MB
- **Variables de entorno**: `DATABASE_URL`, `COOKIDOO_EMAIL`, `COOKIDOO_PASSWORD` (leerlas de SSM en el arranque o ponerlas directamente como env vars de la Lambda para el TFG)

Ventajas:
- Mismo código que el local — `uvicorn alexa_server:app` sigue funcionando en desarrollo.
- Pago por invocación (hasta 1 M req/mes gratis).
- Cold start ~800 ms la primera vez, ~50 ms templados.

Desventajas:
- El `lifespan` de FastAPI corre en cada cold start → se reabre conexión a RDS y se recarga el catálogo de lemmas (~2238 lemmas, rápido). Las invocaciones calientes reutilizan `_conn_holder` — sin problema.

**Recomendación práctica**: Lambda en VPC con **RDS Proxy** delante. RDS Proxy pooling abre y cierra conexiones Postgres de forma eficiente, lo cual es crítico para Lambda (cold starts con connection storms).

#### Opción B — ECS Fargate (si hace falta estado o procesos largos)

Docker image con el uvicorn corriendo 24/7. Mejor latencia (sin cold start), peor coste (~25 €/mes por la tarea mínima + ALB).

Solo tiene sentido si en el futuro el backend mantiene estado en memoria que tardaría en reconstruirse (ej. un caché enorme de embeddings). **No es el caso hoy** → empezar con Lambda + Mangum.

### 2.3 Lambda de la skill (Node.js)

Apenas cambia. Hoy apunta a las URLs de ngrok. Tras la migración, cambiar las tres constantes en `lambda.mjs` (o `index.mjs` en AWS):

```js
const BASE_URL           = 'https://<api-id>.execute-api.eu-west-1.amazonaws.com/prod';
const ENDPOINT_MATCH     = `${BASE_URL}/match-text`;
const ENDPOINT_SAVE      = `${BASE_URL}/save`;
const ENDPOINT_COLLECTIONS = `${BASE_URL}/collections`;
```

Con dominio personalizado (Route 53 + ACM) sería `https://api.thermomix-tfg.dev` en vez del ID de API Gateway.

También eliminar la cabecera `ngrok-skip-browser-warning` del `callBackend` y `callBackendGet` — es específica de ngrok y no hace falta en API Gateway.

### 2.4 Ingesta — manual desde el PC (sin NAT)

Sin NAT Gateway, `ingest.py` no puede correr como Lambda (no tiene salida a internet para llamar a Cookidoo). Se lanza manualmente desde el PC igual que ahora, pero apuntando a RDS en vez de Docker local:

```bash
# Cambiar DATABASE_URL en .env al endpoint de RDS:
DATABASE_URL=postgresql://thermomix:<pass>@<rds-endpoint>:5432/thermomix

# Lanzar como siempre
ingest_nocturno.bat 500 --skip-existing
```

Cuando se quiera automatizar (fase futura con NAT):
1. Empaquetar como Lambda con imagen de contenedor (ZIP excede el límite con `aiohttp`+`psycopg`+`cookidoo-api`).
2. **EventBridge Scheduler** `cron(0 4 * * ? *)` → 04:00 UTC cada día.
3. Timeout 15 min (límite máx). Una corrida de 300 recetas tarda ~3 min.

### 2.5 Red y seguridad

**VPC**: una sola VPC con 2 subnets privadas (para Lambda + RDS) y 2 públicas (para NAT Gateway). Todo en `eu-west-1` (Irlanda) — latencia baja desde España y cumple RGPD sin tocar ACL de datos.

**Security Groups**:
- `sg-rds`: inbound 5432 solo desde `sg-lambda-backend` y `sg-lambda-ingest`.
- `sg-lambda-backend`: outbound 5432 hacia `sg-rds` + outbound 443 hacia `0.0.0.0/0` (para SSM/Secrets Manager).
- `sg-lambda-ingest`: idéntico a backend + outbound 443 (llamar a Cookidoo).

**NAT Gateway** en subnet pública para que las Lambdas en subnet privada puedan salir a internet (hace falta para `ingest.py` → Cookidoo). Cuesta ~32 €/mes — punto dolorido. Alternativa para TFG: usar **VPC endpoints** para Secrets Manager/SSM (evitan el NAT para esos servicios) y dejar que solo `ingest.py` use NAT.

**RDS Proxy**: recomendado pero opcional. Ahorra cold-start connections. Coste fijo ~15 €/mes.

### 2.6 Secretos

Nada de `.env` en AWS. Dos opciones:

- **Secrets Manager**: para la `DATABASE_URL` y las credenciales Cookidoo. Rotación automática opcional. ~0.40 $/secreto/mes.
- **SSM Parameter Store (SecureString)**: gratis, suficiente para un TFG. Menos features que Secrets Manager pero mismo nivel de cifrado KMS.

La Lambda los lee al arrancar (una vez por cold start), por ejemplo:

```python
import boto3, json

ssm = boto3.client("ssm")
DATABASE_URL = ssm.get_parameter(Name="/thermomix/DATABASE_URL",
                                  WithDecryption=True)["Parameter"]["Value"]
```

**Política IAM mínima** para la Lambda: solo `ssm:GetParameter` sobre el prefijo `/thermomix/*`.

### 2.7 Observabilidad

- **CloudWatch Logs** automático para todas las Lambdas. Mantener retención en 30 días (por defecto es *Never Expire* → factura).
- **CloudWatch Metrics**: `Invocations`, `Errors`, `Duration` ya vienen de serie.
- **Log structured**: en lugar de los `print("[db] ...")` actuales, migrar a `logging` con `logging.getLogger(__name__)` y `JSONFormatter` para que CloudWatch indexe los campos.

---

## 3. Pasos exactos para la migración (sin NAT)

Cada paso deja una versión funcional. Verificar antes de pasar al siguiente.

### Paso 1 — Cuenta AWS y RDS

1. Crear cuenta AWS personal en `aws.amazon.com` (tarjeta para verificar, no cobra nada).
2. Consola AWS → RDS → **Create database**:
   - Engine: PostgreSQL 17
   - Template: Free tier
   - Instance: `db.t4g.micro`
   - DB name: `thermomix`, User: `thermomix`, Password: la que quieras
   - **Publicly accessible: Yes**
   - Storage: 20 GB gp3
   - Región: `eu-west-1` (Irlanda)
3. En el Security Group de RDS, añadir regla inbound: `PostgreSQL (5432)` desde `0.0.0.0/0` (temporal para migración; después restringir a las IPs de Lambda de eu-west-1).
4. Habilitar extensión:
   ```sql
   -- conectar al RDS con psql o DBeaver
   CREATE EXTENSION IF NOT EXISTS pg_trgm;
   ```
5. Aplicar el schema:
   ```bash
   psql "postgresql://thermomix:<pass>@<rds-endpoint>:5432/thermomix" -f schema.sql
   psql ... -f migrate_001.sql
   psql ... -f edges_seed.sql
   ```
6. Migrar datos del Docker local:
   ```bash
   pg_dump -h 127.0.0.1 -p 5433 -U thermomix -Fc thermomix > thermomix.dump
   pg_restore -h <rds-endpoint> -U thermomix -d thermomix thermomix.dump
   ```
7. Verificar: `SELECT COUNT(*) FROM recipes;` debe devolver 5219.

### Paso 2 — Probar el backend local contra RDS

Cambiar en `.env`:
```
DATABASE_URL=postgresql://thermomix:<pass>@<rds-endpoint>:5432/thermomix
```
Arrancar `python alexa_server.py` — si conecta y carga los 2238 lemmas, RDS está bien.

### Paso 3 — Empaquetar el backend para Lambda

```bash
# Instalar dependencias en una carpeta
pip install -r requirements.txt -t package/

# Copiar el código fuente
cp alexa_server.py match_engine.py normalize.py package/

# Crear el ZIP
cd package && zip -r ../backend.zip . && cd ..
```

### Paso 4 — Crear la Lambda backend

1. Consola AWS → Lambda → **Create function**
   - Nombre: `thermomix-backend`
   - Runtime: **Python 3.12**
   - Región: `eu-west-1`
2. Subir `backend.zip` (Upload from → .zip file).
3. Handler: `alexa_server.handler`
4. Configuration → General:
   - Timeout: **30 segundos**
   - Memory: **256 MB**
5. Configuration → Environment variables — añadir:
   - `DATABASE_URL` = `postgresql://thermomix:<pass>@<rds-endpoint>:5432/thermomix`
   - `COOKIDOO_EMAIL` = tu email de Cookidoo
   - `COOKIDOO_PASSWORD` = tu password de Cookidoo
6. **Deploy** (si no lo ha hecho automáticamente al subir el ZIP).

### Paso 5 — Crear API Gateway

1. Consola AWS → API Gateway → **Create API** → HTTP API
2. Add integration → Lambda → seleccionar `thermomix-backend`
3. Route: `ANY /{proxy+}` → `thermomix-backend` (captura todas las rutas)
4. Stage: `prod` (auto-deploy: Yes)
5. Copiar la URL del endpoint: `https://<api-id>.execute-api.eu-west-1.amazonaws.com/prod`
6. Probar desde PowerShell:
   ```powershell
   Invoke-RestMethod https://<api-id>.execute-api.eu-west-1.amazonaws.com/prod/health
   Invoke-RestMethod https://<api-id>.execute-api.eu-west-1.amazonaws.com/prod/collections
   ```

### Paso 6 — Actualizar la Lambda de Alexa (Node.js)

En la Lambda de la skill (`index.mjs`), cambiar las tres constantes:
```js
const BASE_URL           = 'https://<api-id>.execute-api.eu-west-1.amazonaws.com/prod';
const ENDPOINT_MATCH     = `${BASE_URL}/match-text`;
const ENDPOINT_SAVE      = `${BASE_URL}/save`;
const ENDPOINT_COLLECTIONS = `${BASE_URL}/collections`;
```
Y eliminar el header `ngrok-skip-browser-warning` del `callBackend` y `callBackendGet`.
**Deploy**.

### Paso 7 — Verificar end-to-end desde Alexa

Simulador Alexa Developer Console → Test:
- "tengo pollo y arroz" → lista 5 recetas
- "la segunda" → pregunta colección
- "en dieta andres" → confirma guardado

Si funciona: **ngrok y Docker ya no son necesarios para el flujo de Alexa**.

---

## 4. Coste estimado mensual

Arquitectura adoptada (sin NAT):

| Componente | Coste aprox. |
|---|---|
| RDS `db.t4g.micro` (Single-AZ) | 13 €/mes (gratis primeros 12 meses con cuenta nueva) |
| Lambda backend | 0 € (free tier permanente) |
| API Gateway HTTP | 0 € (<1M req/mes, free tier permanente) |
| CloudWatch Logs | <1 € |
| **Total** | **~14 €/mes** (0 € durante el primer año) |

Elementos descartados y por qué:
- **NAT Gateway** (32 €/mes) → no necesario porque RDS es público y `ingest.py` corre desde el PC.
- **Secrets Manager** (1.20 €/mes) → sustituido por variables de entorno directas en la Lambda para el TFG.
- **RDS Proxy** (15 €/mes) → no necesario con el volumen de uso del TFG.

---

## 5. Herramientas para no hacerlo a mano

Para el TFG, **hacerlo con Terraform** desde el principio. Todo en código, reproducible, documentable en la memoria.

Estructura sugerida:

```
infra/
├── main.tf              # providers, backend S3 para el state
├── vpc.tf               # VPC, subnets, NAT
├── rds.tf               # instancia Postgres
├── lambda_backend.tf    # Mangum-wrapped FastAPI
├── lambda_ingest.tf     # ingesta programada
├── apigw.tf             # HTTP API
├── secrets.tf           # SSM parameters
└── outputs.tf           # endpoint URL, etc.
```

Alternativa más ligera: **AWS SAM** o **Serverless Framework** — pensadas específicamente para Lambda + API Gateway, generan mucho boilerplate automáticamente. SAM te deja un `template.yaml` declarativo que también se puede explicar en la memoria.

---

## 6. Checklist antes de entregar

- [ ] RDS con snapshot automatizado activado (7 días de retención es gratis).
- [ ] `CloudWatch Logs` con retención de 30 días en todas las funciones.
- [ ] IAM roles por principio de menor privilegio (no `*` en Action o Resource).
- [ ] Endpoint API Gateway con **throttling** configurado (100 req/s burst, 50 req/s steady) para evitar sustos en la factura.
- [ ] Dominio de la skill Alexa en "Development" apuntando al endpoint AWS, no al ngrok.
- [ ] El `DIARIO_TFG.md` actualizado con la fecha de corte de desarrollo local.
- [ ] Script `migracion.md` (este documento) con las decisiones finales y coste real medido tras un mes.

---

## 7. Riesgos conocidos y cómo mitigarlos

- **Cookidoo bloquea la IP de AWS**. Probable si la ingesta va muy agresiva. Mitigación: mantener la concurrencia a 5 (ya está), añadir `User-Agent` realista, distribuir la ingesta en el tiempo. Plan B: corre `ingest.py` desde una EC2 con IP estática residencial (proxy) — no ideal.
- **Lambda cold start + VPC = 2-3 s de latencia inicial**. La primera consulta del día la cobra la espera. Mitigación: provisioned concurrency = 1 (~5 €/mes extra) mantiene la Lambda caliente; o un cron EventBridge que pinguee `/health` cada 5 minutos.
- **Secreto rotado sin actualizar la Lambda**. Si se cambia la password de RDS en Secrets Manager, la Lambda viva sigue con la vieja en memoria. Mitigación: setear TTL corto al valor cacheado (re-leer secreto cada N invocaciones) o reiniciar la Lambda con una nueva versión tras rotar.
- **Factura inesperada por tráfico Alexa masivo**. Throttling en API Gateway + alarma CloudWatch en `Lambda.Invocations > 10k/hora` con notificación SNS.
