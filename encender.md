# Cómo arrancar el sistema completo

Pasos en orden para tener el flujo **Alexa → Lambda → ngrok → FastAPI → Postgres** funcionando como en este momento. Pensado para retomar el desarrollo desde un PC apagado.

---

## Resumen del orden

```
1. Docker  (Postgres en 5433)
2. FastAPI (python alexa_server.py — puerto 8000)
3. ngrok   (túnel https → 8000)
4. AWS     (verificar que la Lambda apunta al subdominio ngrok)
5. Alexa   (skill activa en el Developer Console)
6. Test    (curl /health, prueba por voz)
```

Si una pieza intermedia falla, las siguientes no podrán arrancar correctamente. Ve verificando cada paso antes de pasar al siguiente.

---

## 1. Levantar la base de datos (Docker)

Abre una terminal en la raíz del proyecto:

```bash
docker compose up -d
```

Verifica que está arriba:

```bash
docker compose ps
```

Debe aparecer un contenedor `postgres` con estado `Up`. El puerto host es **5433** (no 5432 — colisiona con el Postgres nativo de Windows; ver §6.2 del DIARIO).

Comprobación rápida de que la BD responde:

```powershell
docker exec -it $(docker compose ps -q postgres) psql -U thermomix -d thermomix -c "SELECT COUNT(*) FROM recipes;"
```

Debe devolver **300** (o el valor actual del catálogo).

> Si Docker Desktop no está arrancado: abrirlo desde el menú de inicio y esperar al icono verde antes de ejecutar `docker compose up -d`.

---

## 2. Arrancar el servidor FastAPI

En **otra** terminal, en la raíz del proyecto:

```bash
python alexa_server.py
```

Salida esperada:

```
[db] conectado a 127.0.0.1:5433/thermomix
[db] 668 lemmas en catálogo
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Deja esta terminal abierta**. Aquí ves en vivo cada petición de Alexa, los lemmas reconocidos y las recetas devueltas.

Verifica desde otra terminal:

```bash
curl http://localhost:8000/health
```

Debe responder `{"ok":true}`.

> Si falla con `Falta DATABASE_URL en .env`: comprueba que existe el archivo `.env` con las tres variables (`COOKIDOO_EMAIL`, `COOKIDOO_PASSWORD`, `DATABASE_URL`). Plantilla en `.env.example`.

---

## 3. Abrir el túnel ngrok

En **otra** terminal:

```bash
ngrok http --url=underdone-snide-onstage.ngrok-free.dev 8000
```

Salida esperada: tabla con `Forwarding https://underdone-snide-onstage.ngrok-free.dev → http://localhost:8000`.

> El flag `--url=...` fuerza el subdominio reservado de la cuenta free. Sin él, ngrok asigna uno aleatorio cada vez y la Lambda dejaría de encontrar el endpoint.

> Si ngrok dice que el dominio está en uso: hay otro proceso ngrok abierto en alguna ventana — ciérralo o mata el proceso (`Get-Process ngrok | Stop-Process` en PowerShell).

Comprobación end-to-end del túnel:

```bash
curl https://underdone-snide-onstage.ngrok-free.dev/health
```

Debe responder `{"ok":true}` igual que el paso 2 pero atravesando ngrok.

> El dashboard web de ngrok en `http://127.0.0.1:4040` muestra cada petición que pasa por el túnel — útil para depurar si Alexa no llega al backend.

---

## 4. Verificar la Lambda en AWS

La Lambda **no se "enciende"** —siempre está lista para invocarse cuando Alexa la llama—. Lo que sí hay que comprobar es:

1. Acceder a la consola AWS → región **eu-west-1** (Irlanda) → Lambda → tu función (la que está enlazada a la skill).
2. En la pestaña **Code**, abrir `index.mjs` y comprobar que las constantes apuntan al subdominio ngrok actual:

   ```js
   const ENDPOINT_MATCH       = 'https://underdone-snide-onstage.ngrok-free.dev/match-text';
   const ENDPOINT_SAVE        = 'https://underdone-snide-onstage.ngrok-free.dev/save';
   const ENDPOINT_COLLECTIONS = 'https://underdone-snide-onstage.ngrok-free.dev/collections';
   ```

   > `ENDPOINT_SAVE` apunta ahora a `/save` (no a `/match-and-save-text` como antes del refactor de §14).

3. Si has cambiado algo del código, **Deploy** (botón naranja arriba a la derecha). Sin Deploy los cambios no entran en vigor.
4. Comprobar que el **Runtime** sigue siendo `Node.js 20.x` o superior (`fetch` global solo existe desde Node 18).

> Si llevas semanas sin tocar la Lambda y AWS la ha hibernado, no hay que hacer nada: la primera invocación tras Alexa la "despierta" automáticamente (cold start de 2-3 s).

---

## 5. Verificar la skill en el Alexa Developer Console

1. Entrar en `developer.amazon.com/alexa/console/ask`.
2. Abrir la skill `mi thermomix`.
3. Pestaña **Build** → comprobar que el **Endpoint** de la skill (sección "Endpoint" del menú lateral) tiene el ARN de tu Lambda y dice "Default Region".
4. Pestaña **Test** → toggle arriba a la izquierda en **Development**.

> Si has cambiado el modelo de interacción (intents, slots, samples) hay que pulsar **Build Model** y esperar a que termine. Sin rebuild los cambios no se aplican.

---

## 6. Probar todo

### 6.1 Prueba HTTP directa al endpoint ngrok

```powershell
Invoke-RestMethod -Uri https://underdone-snide-onstage.ngrok-free.dev/match-text `
    -Method Post -ContentType 'application/json' `
    -Body '{"text":"tengo pollo y arroz","limit":3}' | ConvertTo-Json -Depth 5
```

Debes ver `query.matched` con los lemmas y `results` con recetas.

### 6.2 Prueba de los nuevos endpoints

Listar colecciones:

```powershell
Invoke-RestMethod -Uri https://underdone-snide-onstage.ngrok-free.dev/collections | ConvertTo-Json -Depth 3
```

Guardar una receta en una colección existente:

```powershell
Invoke-RestMethod -Uri https://underdone-snide-onstage.ngrok-free.dev/save `
    -Method Post -ContentType 'application/json' `
    -Body '{"recipe_id":"r108828","collection_name":"dieta andres","create_if_missing":false}' | ConvertTo-Json -Depth 3
```

Debes ver `saved.collection_name = "DIETA ANDRES"` (la normalización sin tildes/mayúsculas funciona).

### 6.3 Prueba por voz desde el simulador — flujo multi-turno

En la pestaña **Test** del Developer Console (toggle en **Development**):

**Flujo feliz (colección existente):**
1. *"abre mi thermomix"* → bienvenida.
2. *"tengo pollo y arroz"* → Alexa lee hasta 5 recetas con ordinal ("La primera…").
3. *"la segunda"* → Alexa confirma la receta y pregunta en qué colección guardarla.
4. *"en dieta andres"* → Alexa confirma guardado. La receta aparece en Cookidoo.

**Flujo con colección incorrecta:**
1–3. Igual que arriba.
4. *"en colección inventada"* → Alexa lista todas tus colecciones y pregunta si quieres crear esa nueva.
5. *"sí"* → Alexa crea la colección y guarda la receta dentro.
   (O *"no"* → Alexa vuelve a pedir colección.)

**Cancelar en cualquier momento:**
- *"cancela"* o *"para"* → Alexa limpia el estado y se despide.

### 6.4 Prueba en un Echo real

Asegúrate de que el dispositivo está en la misma cuenta Amazon que el Developer Console. Cualquier Echo emparejado a esa cuenta tiene la skill disponible automáticamente cuando está en Development.

---

## Apagar el sistema

En orden inverso al de arranque:

1. Cerrar la skill desde el simulador (no es estrictamente necesario, se hace solo).
2. `Ctrl+C` en la terminal de **ngrok**.
3. `Ctrl+C` en la terminal de **uvicorn** (alexa_server.py).
4. `docker compose down` (sin `-v` — `-v` borra el volumen y perderías la BD).

La Lambda y la skill en AWS no requieren "apagado": siguen ahí pero no consumen nada mientras no se invocan.

---

## Problemas habituales y diagnóstico rápido

| Síntoma | Probable causa | Cómo arreglar |
|---|---|---|
| `psycopg.OperationalError: password authentication failed` | Hay otro Postgres en 5432; Docker bindea pero las conexiones van al nativo | Comprobar que `DATABASE_URL` usa puerto **5433**, no 5432 |
| `Falta DATABASE_URL en .env` | No se está leyendo el `.env` | Ejecutar `python alexa_server.py` desde la raíz del proyecto, no desde otra carpeta |
| ngrok dice "tunnel session already exists" | Otra instancia ngrok abierta | `Get-Process ngrok \| Stop-Process` en PowerShell, reabrir |
| Alexa contesta `"Cannot POST /match-text"` con HTML | Túnel ngrok apuntando al puerto equivocado | Verificar `http://127.0.0.1:4040/api/tunnels` → `addr` debe ser `localhost:8000` |
| Alexa dice `"Error: TypeError. fetch is not defined"` | Runtime Lambda < Node 18 | Cambiar Runtime a Node 20.x en la consola Lambda |
| `cookidoo` falla con `CookidooAuthException` | Token caducado y/o credenciales malas | Las credenciales viven en `.env`; el backend reintenta una vez automáticamente |
| El primer guardado tarda ~2 s | Login Cookidoo perezoso, primera vez | Normal; siguientes peticiones reutilizan la sesión y bajan a ~250 ms |
| Alexa no reconoce "la segunda" | `ElegirRecetaIntent` no está en el modelo o el modelo no se recompilado | Añadir el intent en la consola y pulsar **Build Model** |
| Alexa no reconoce "en dieta andres" | `ElegirColeccionIntent` no está en el modelo | Igual que arriba |
| `/save` devuelve `collection_not_found` con colección que existe | Diferencia de mayúsculas/tildes → el backend normaliza, pero comprobar que `_norm_collection_name` está desplegado | Reiniciar el servidor FastAPI |
| La receta no aparece en la colección esperada | La colección fue renombrada en Cookidoo | `GET /collections` para ver los nombres actuales |

---

## Recordatorios

- El `.env` **no está versionado** (está en `.gitignore`). Si cambias de máquina, copia `.env.example` y rellena las credenciales.
- El subdominio `underdone-snide-onstage.ngrok-free.dev` está reservado a la cuenta ngrok del autor del TFG. Si otra persona arranca el sistema, tendrá que pasar otro `--url=` o aceptar un subdominio aleatorio y actualizar el código de la Lambda.
- Las credenciales `COOKIDOO_EMAIL`/`COOKIDOO_PASSWORD` del `.env` corresponden a **una única cuenta Thermomix**; cualquiera que invoque la skill estará escribiendo en esa cuenta. Limitación deliberada para la fase de desarrollo (ver §12.7 del DIARIO).
