# Plan de migración a AWS

**Autor**: Andrés Carrero Fraile
**Fecha**: 2026-04-25

Este documento describe cómo pasar el proyecto del estado actual (BD en Docker local, FastAPI en uvicorn, túnel ngrok) a una arquitectura totalmente en AWS, apta para producción y para entregar como parte del TFG.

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

#### Opción A — Lambda + Mangum (recomendada)

[Mangum](https://mangum.io) envuelve una ASGI app (FastAPI) para que corra como handler Lambda. La Lambda se pone detrás de API Gateway y el resto del código no cambia.

```python
# alexa_server.py (mismas rutas /match, /match-text, /health)
from mangum import Mangum

app = FastAPI(lifespan=lifespan)
# ... rutas ...

handler = Mangum(app)   # <- nuevo entry point para Lambda
```

Ventajas:
- Mismo código que el local — `uvicorn alexa_server:app` sigue funcionando en desarrollo, `Mangum(app)` es el punto de entrada en AWS.
- Pago por invocación (hasta 1 M req/mes gratis).
- Cold start ~800 ms la primera vez, ~50 ms templados.

Desventajas:
- El `lifespan` de FastAPI corre en cada cold start → se reabre conexión a RDS y se recarga el catálogo de lemmas. No es drama pero hay que ser conscientes. Alternativa: mover la carga a un **container image Lambda** con `SnapStart` (Python todavía no soporta SnapStart, solo Java — no aplica).
- Lambda sin VPC no puede acceder a RDS (RDS vive en VPC). Opciones: (a) Lambda en la misma VPC + RDS Proxy, (b) RDS público solo durante pruebas.

**Recomendación práctica**: Lambda en VPC con **RDS Proxy** delante. RDS Proxy pooling abre y cierra conexiones Postgres de forma eficiente, lo cual es crítico para Lambda (cold starts con connection storms).

#### Opción B — ECS Fargate (si hace falta estado o procesos largos)

Docker image con el uvicorn corriendo 24/7. Mejor latencia (sin cold start), peor coste (~25 €/mes por la tarea mínima + ALB).

Solo tiene sentido si en el futuro el backend mantiene estado en memoria que tardaría en reconstruirse (ej. un caché enorme de embeddings). **No es el caso hoy** → empezar con Lambda + Mangum.

### 2.3 Lambda de la skill (Node.js)

Apenas cambia. Hoy apunta a `https://underdone-snide-onstage.ngrok-free.dev/match-text`. Tras la migración:

```js
const ENDPOINT_API = 'https://<api-id>.execute-api.eu-west-1.amazonaws.com/prod/match-text';
```

o con **dominio personalizado** (`api.thermomix-tfg.dev`) si se configura Route 53 + ACM.

Se puede quitar la cabecera `ngrok-skip-browser-warning` — es específica de ngrok.

### 2.4 Ingesta — Lambda programada

El `ingest.py` actual es un script one-shot. Para que corra cada 24 h:

1. Empaquetarlo como Lambda con imagen de contenedor (ZIP excede el límite si depende de `aiohttp`, `psycopg`, `cookidoo-api`).
2. **EventBridge Scheduler** con cron `cron(0 4 * * ? *)` → invoca la Lambda todos los días a las 04:00 UTC.
3. Timeout de la Lambda a 15 min (límite máx). Una corrida completa de 300 recetas tarda ~3 min.
4. Para descubrimiento **incremental**, añadir filtro por `publishedAt` del endpoint público: solo descargar IDs publicados en las últimas 48 h (margen de un día por si la ingesta anterior falló).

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

## 3. Orden sugerido de ejecución

Iterativo, cada paso deja una versión funcional:

1. **Crear RDS, migrar schema + datos** (con la BD accesible desde tu IP). Probar con el `alexa_server.py` local apuntando a RDS en vez de Docker → cambiar `DATABASE_URL` y ya.
2. **Desplegar el backend como Lambda + API Gateway** (Mangum), pero todavía con RDS público y sin VPC. Probar contra el endpoint API Gateway desde tu máquina.
3. **Actualizar el `ENDPOINT_API` de la Lambda de la skill** al endpoint API Gateway. Probar desde el simulador Alexa.
4. **Meter la Lambda backend en VPC**, crear el NAT Gateway, cerrar RDS a acceso público. Primera vez que el tráfico es 100% privado.
5. **Mover secretos a SSM/Secrets Manager**. Quitar variables de entorno en Lambda.
6. **Convertir `ingest.py` a Lambda programada con EventBridge**. A partir de aquí la BD se auto-actualiza.
7. **(Opcional) RDS Proxy delante de RDS** para mitigar connection storms en cold starts masivos.
8. **(Opcional) Dominio propio** con Route 53 + ACM para que el endpoint sea `api.thermomix-tfg.dev`.

---

## 4. Coste estimado mensual

| Componente           | Coste aprox. |
|---------------------|--------------|
| RDS `t4g.micro` SA  | 13 €         |
| Lambda backend      | 0 € (free tier) |
| Lambda ingesta      | 0 € (1/día)  |
| API Gateway HTTP    | 0 € (<1M req/mes) |
| NAT Gateway         | 32 €         |
| Secrets Manager (3) | 1.20 €       |
| CloudWatch Logs     | <1 €         |
| **Total**           | **~47 €/mes** |

El **NAT Gateway domina**. Para TFG, alternativa: dejar las Lambdas fuera de VPC y RDS con `Publicly accessible = Yes` + Security Group restrictivo por IP de las ranges Lambda de `eu-west-1` (documentado por AWS). Es menos elegante pero reduce el coste a ~15 €/mes.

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
