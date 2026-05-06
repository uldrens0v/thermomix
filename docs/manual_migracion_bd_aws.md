# Manual de migración de la BD PostgreSQL a AWS RDS

**Proyecto**: TFG Thermomix-Alexa  
**Autor**: Andrés Carrero Fraile  
**Fecha**: 2026-05-04  
**Objetivo**: sacar la BD de Docker local y dejarla corriendo en Amazon RDS, sin nada pendiente en local.

---

## Estado de partida

| Qué | Dónde |
|-----|-------|
| PostgreSQL 17 | Docker, `127.0.0.1:5433` (el 5432 lo ocupa Postgres nativo de Windows) |
| Base de datos | `thermomix`, usuario `thermomix` |
| Contenido | ~2 639 recetas, 1 652 ingredientes, 30 838 enlaces, 28 edges |
| Extensión requerida | `pg_trgm` (usada por `match_engine.py`) |
| Ficheros de schema | `schema.sql`, `migrate_001.sql`, `edges_seed.sql` |

---

## Fase 0 — Pre-requisitos

### 0.1 Herramientas a instalar una sola vez

```powershell
# AWS CLI v2
winget install Amazon.AWSCLI

# Verificar que tienes pg_dump y psql en el PATH
pg_dump --version   # necesitas >= 15; instala PostgreSQL Windows si no aparece
psql --version
```

> Si solo tienes Postgres en el contenedor Docker puedes correr `pg_dump` desde dentro:
> ```powershell
> docker exec -it <nombre_contenedor> pg_dump --version
> ```

### 0.2 Configurar credenciales AWS

```powershell
aws configure
# AWS Access Key ID:     <tu-access-key>
# AWS Secret Access Key: <tu-secret-key>
# Default region name:   eu-west-1
# Default output format: json
```

Comprueba que funciona:
```powershell
aws sts get-caller-identity
```

---

## Fase 1 — Crear la instancia RDS

### 1.1 Crear el Security Group

```powershell
# Crear SG en tu VPC por defecto
$SG_ID = aws ec2 create-security-group `
    --group-name "sg-rds-thermomix" `
    --description "Acceso RDS Thermomix TFG" `
    --query "GroupId" --output text

# Permitir acceso desde tu IP actual (para la migración)
$MY_IP = (Invoke-WebRequest -Uri "https://api.ipify.org" -UseBasicParsing).Content
aws ec2 authorize-security-group-ingress `
    --group-id $SG_ID `
    --protocol tcp --port 5432 `
    --cidr "$MY_IP/32"

Write-Host "SG creado: $SG_ID"
```

### 1.2 Crear la instancia RDS

```powershell
aws rds create-db-instance `
    --db-instance-identifier thermomix-tfg `
    --db-instance-class db.t4g.micro `
    --engine postgres `
    --engine-version "17" `
    --master-username thermomix `
    --master-user-password "CAMBIA_ESTO_POR_PASS_SEGURA" `
    --db-name thermomix `
    --allocated-storage 20 `
    --storage-type gp3 `
    --vpc-security-group-ids $SG_ID `
    --publicly-accessible `
    --no-multi-az `
    --backup-retention-period 7 `
    --region eu-west-1
```

> **Notas**:
> - `db.t4g.micro` = ~13 €/mes. Es suficiente para el TFG.
> - `--publicly-accessible` es temporal: necesario para la migración desde tu máquina. Se cierra en la Fase 5.
> - `--backup-retention-period 7` activa snapshots automáticos diarios (gratis hasta 7 días).

### 1.3 Esperar a que esté disponible (~5-10 min)

```powershell
aws rds wait db-instance-available --db-instance-identifier thermomix-tfg
Write-Host "RDS disponible"
```

### 1.4 Obtener el endpoint

```powershell
$RDS_ENDPOINT = aws rds describe-db-instances `
    --db-instance-identifier thermomix-tfg `
    --query "DBInstances[0].Endpoint.Address" `
    --output text

Write-Host "Endpoint: $RDS_ENDPOINT"
```

Guárdalo — lo usarás en todos los pasos siguientes.

---

## Fase 2 — Preparar el schema en RDS

### 2.1 Conectar y habilitar la extensión

```powershell
# Sustituye <ENDPOINT> y <PASS> por los tuyos
psql "postgresql://thermomix:<PASS>@<ENDPOINT>:5432/thermomix" -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;"
```

### 2.2 Aplicar los ficheros de schema en orden

```powershell
$CONN = "postgresql://thermomix:<PASS>@<ENDPOINT>:5432/thermomix"

psql $CONN -f schema.sql
psql $CONN -f migrate_001.sql
psql $CONN -f edges_seed.sql
```

Verificar que las tablas existen:
```powershell
psql $CONN -c "\dt"
```

Debes ver: `edges`, `ingredients`, `not_found`, `recipe_ingredients`, `recipes`.

---

## Fase 3 — Volcar y restaurar los datos

### 3.1 Dump del contenedor local (puerto 5433)

```powershell
# Opción A: pg_dump nativo apuntando al contenedor
pg_dump -h 127.0.0.1 -p 5433 -U thermomix -Fc thermomix -f thermomix_backup.dump

# Opción B: pg_dump desde dentro del contenedor (si no tienes pg_dump nativo)
docker exec -t <nombre_contenedor> pg_dump -U thermomix -Fc thermomix > thermomix_backup.dump
```

El flag `-Fc` genera formato custom comprimido (~más rápido para restore).

### 3.2 Restore en RDS

```powershell
pg_restore `
    -h <ENDPOINT> `
    -p 5432 `
    -U thermomix `
    -d thermomix `
    --no-owner `
    --no-acl `
    -v `
    thermomix_backup.dump
```

> `--no-owner` y `--no-acl` evitan errores por diferencias de permisos entre el usuario local y el de RDS.

### 3.3 Verificar integridad de los datos

```powershell
$CONN = "postgresql://thermomix:<PASS>@<ENDPOINT>:5432/thermomix"

psql $CONN -c "SELECT COUNT(*) FROM recipes;"         # debe ser ~2639
psql $CONN -c "SELECT COUNT(*) FROM ingredients;"     # debe ser ~1652
psql $CONN -c "SELECT COUNT(*) FROM recipe_ingredients;" # debe ser ~30838
psql $CONN -c "SELECT COUNT(*) FROM edges;"           # debe ser 28
```

Si los números coinciden con el local, la migración es correcta.

---

## Fase 4 — Actualizar la configuración del proyecto

### 4.1 Nueva DATABASE_URL

La cadena de conexión cambia de `localhost:5433` a `<ENDPOINT>:5432`:

```
postgresql://thermomix:<PASS>@<ENDPOINT>:5432/thermomix
```

### 4.2 Actualizar `.env` (mientras usas el servidor local en desarrollo)

En tu `.env` local:
```env
DATABASE_URL=postgresql://thermomix:<PASS>@<ENDPOINT>:5432/thermomix
```

### 4.3 Comprobar que `alexa_server.py` funciona contra RDS

```powershell
# Arranca el servidor local (ya no necesita Docker)
uvicorn alexa_server:app --port 8000

# En otra terminal, prueba el health check
curl http://localhost:8000/health

# Prueba un match real
curl -X POST http://localhost:8000/match-text `
     -H "Content-Type: application/json" `
     -d '{"text": "pollo zanahoria cebolla"}'
```

Si el match devuelve recetas, el servidor local está usando RDS correctamente.

---

## Fase 5 — Cerrar el acceso público a RDS

Una vez verificado que todo funciona, quita el acceso público y restringe el Security Group.

> **Importante**: si todavía no has desplegado el backend en Lambda/Fargate, deja el acceso público activo hasta que lo hagas. Este paso se hace al final.

```powershell
# Revocar el acceso desde tu IP
aws ec2 revoke-security-group-ingress `
    --group-id $SG_ID `
    --protocol tcp --port 5432 `
    --cidr "$MY_IP/32"

# Hacer la instancia privada (no accesible desde internet)
aws rds modify-db-instance `
    --db-instance-identifier thermomix-tfg `
    --no-publicly-accessible `
    --apply-immediately
```

A partir de aquí, solo las Lambdas en la misma VPC (con su Security Group autorizado en `sg-rds-thermomix`) pueden conectar a RDS.

---

## Fase 6 — Parar y eliminar el contenedor Docker local

Solo cuando hayas verificado que:
- [x] Los datos están en RDS y los conteos coinciden.
- [x] El servidor local (`alexa_server.py`) funciona contra RDS.
- [x] (Opcional) El backend ya está desplegado en Lambda y funciona.

```powershell
# Ver el nombre/ID del contenedor
docker ps

# Parar el contenedor
docker stop <nombre_contenedor>

# Eliminarlo (irreversible)
docker rm <nombre_contenedor>

# Opcional: eliminar la imagen si ya no la necesitas
docker rmi postgres:17
```

> Guarda el fichero `thermomix_backup.dump` antes de eliminar el contenedor. Es tu copia de seguridad local.

---

## Fase 7 — Secretos: sacar la contraseña del `.env`

Para no tener la contraseña de RDS en texto claro en `.env` (especialmente si subes el backend a Lambda), guárdala en **AWS SSM Parameter Store**.

```powershell
# Guardar la DATABASE_URL como SecureString (cifrada con KMS)
aws ssm put-parameter `
    --name "/thermomix/DATABASE_URL" `
    --value "postgresql://thermomix:<PASS>@<ENDPOINT>:5432/thermomix" `
    --type SecureString `
    --region eu-west-1

# Verificar
aws ssm get-parameter --name "/thermomix/DATABASE_URL" --with-decryption --query "Parameter.Value" --output text
```

En el código Python (Lambda o local con el rol IAM configurado):
```python
import boto3

ssm = boto3.client("ssm", region_name="eu-west-1")
DATABASE_URL = ssm.get_parameter(
    Name="/thermomix/DATABASE_URL",
    WithDecryption=True
)["Parameter"]["Value"]
```

Repite el mismo proceso para `COOKIDOO_EMAIL` y `COOKIDOO_PASSWORD`:
```powershell
aws ssm put-parameter --name "/thermomix/COOKIDOO_EMAIL"    --value "<email>"    --type SecureString
aws ssm put-parameter --name "/thermomix/COOKIDOO_PASSWORD" --value "<password>" --type SecureString
```

---

## Resumen de lo que desaparece del local

| Componente | Antes | Después |
|---|---|---|
| PostgreSQL | Docker en puerto 5433 | RDS en AWS (eu-west-1) |
| `.env` con pass de BD | Fichero en disco | SSM Parameter Store |
| `uvicorn` local | Terminal abierta | Lambda + API Gateway (Fase separada) |
| `ngrok` | Túnel para exponer el server | URL fija de API Gateway |

---

## Troubleshooting frecuente

### `pg_dump: error: connection to server failed: FATAL: password authentication failed`
Comprueba usuario y password. El usuario por defecto en RDS es el que pusiste en `--master-username`.

### `pg_restore: error: could not execute query: ERROR: extension "pg_trgm" does not exist`
Ejecuta primero `CREATE EXTENSION IF NOT EXISTS pg_trgm;` antes del restore, o añade `--schema-only` para aplicarlo con el schema.

### `psycopg.OperationalError: could not connect to server`
- Verifica que tu IP está en el Security Group: `aws ec2 describe-security-groups --group-ids $SG_ID`
- Verifica que `--publicly-accessible` está en `Yes` durante la migración.

### El restore tarda mucho
Normal para 30 000 filas. Puedes ver el progreso con la flag `-v` que ya está incluida.

### `SELECT COUNT(*) FROM recipes` da menos filas que el local
Lanza el restore de nuevo con `--clean` para limpiar primero:
```powershell
pg_restore -h <ENDPOINT> -p 5432 -U thermomix -d thermomix --no-owner --no-acl --clean -v thermomix_backup.dump
```

---

## Coste estimado (solo BD)

| Componente | Precio/mes |
|---|---|
| `db.t4g.micro` Single-AZ | ~13 € |
| Storage 20 GB gp3 | ~2.30 € |
| Snapshots automáticos (7 días) | Gratis |
| Transferencia de datos (interna AWS) | Gratis |
| **Total BD** | **~15 €/mes** |

> El resto de la arquitectura (Lambda backend, API Gateway, NAT Gateway) está documentado en `migracion.md`.
