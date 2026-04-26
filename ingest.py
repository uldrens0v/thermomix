"""Ingesta de recetas Cookidoo -> PostgreSQL.

Flujo:
  1. Descubre IDs de receta via endpoint publico de busqueda (sin login)
     con queries variadas para cubrir diferentes categorias.
  2. Se loguea en Cookidoo y descarga detalles (ingredientes, tiempos, etc.)
     usando la libreria cookidoo-api.
  3. Persiste en Postgres normalizando ingredientes (tabla catalogo + junction).
     Commit por lotes para que una corrida nocturna no se pierda si peta.

Uso:
    python ingest.py                       # 300 recetas
    python ingest.py --target 50           # prueba rapida
    python ingest.py --target 3000 --skip-existing --batch-size 25
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import selectors
import sys
import time
import unicodedata
from dataclasses import asdict, is_dataclass
from typing import Any

import aiohttp
import psycopg
from dotenv import load_dotenv

from normalize import canonicalize

# psycopg async no funciona con ProactorEventLoop (default en Windows)
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from cookidoo_api import Cookidoo, CookidooConfig
from cookidoo_api.exceptions import CookidooAuthException, CookidooRequestException
from cookidoo_api.helpers import cookidoo_recipe_details_from_json
from cookidoo_api.types import CookidooLocalizationConfig


SEARCH_URL = "https://cookidoo.es/search/es-ES"

# Localizacion espanola: auth contra es.tmmobile..., contenido en es-ES.
# El servidor devuelve el idioma NATIVO de la receta (campo `language` del JSON),
# asi que filtramos en fetch descartando las que no sean 'es' (ej. hay PT mezcladas).
SPAIN_LOCALE = CookidooLocalizationConfig(
    country_code="es",
    language="es-ES",
    url="https://cookidoo.es/foundation/es-ES",
)

# Queries para descubrir IDs. Pruebas empiricas (2026-04-27) mostraron que el
# endpoint publico /search/es-ES NO filtra por idioma, solo por mercado:
# Iberia trae cola paneuropea (ro, de, pl, en, fr, ...) sobre la base ES.
# Tras tener 2453 recetas ES, queries genericas internacionales devuelven
# >90% de IDs en otros idiomas. Por eso esta lista esta sesgada a vocabulario
# hispano-especifico (platos regionales, productos tipicos, terminos puramente
# castellanos) que aflora recetas ES que no salieron en las primeras corridas.
VARIETY_QUERIES: list[str] = [
    # Base general (siguen aportando ES en primeras paginas)
    "pollo", "ternera", "cerdo", "pescado", "marisco", "cordero",
    "atun", "salmon", "merluza", "bacalao", "sardina", "gambas",
    "pavo", "conejo", "jamon", "chorizo", "salchicha", "longaniza",
    "morcilla", "lomo", "solomillo", "costilla", "rabo", "callos",
    "asadura", "menudillos", "morcillo", "presa", "secreto", "panceta",
    "pasta", "arroz", "pan", "pizza", "hamburguesa", "tortilla",
    "fideos", "fideua", "paella", "empanada", "empanadilla", "croqueta",
    "albondiga", "ensalada", "sopa", "crema", "puchero", "potaje",
    "guiso", "estofado", "asado", "salsa",
    "verdura", "legumbre", "patata", "huevo", "queso", "setas",
    "calabacin", "berenjena", "espinacas", "brocoli", "coliflor",
    "tomate", "zanahoria", "pimiento", "calabaza", "judias", "lentejas",
    "garbanzos", "alcachofa", "puerro", "champinones", "esparragos",
    "acelgas", "habas", "guisantes", "remolacha", "rabanos", "nabo",
    # Postres en castellano
    "postre", "tarta", "galleta", "chocolate", "bizcocho",
    "flan", "natilla", "helado", "magdalena", "yogur",
    "arroz con leche", "torrija", "rosquilla", "polvoron", "mantecado",
    "turron", "roscon", "panellet", "pestino", "borrachuelo",
    "leche frita", "tocino de cielo", "buñuelo", "churro", "porra",
    "crema catalana", "filloa", "mona", "casadiella", "ensaimada",
    # Platos tipicos espanoles (mucho ES garantizado)
    "gazpacho", "salmorejo", "ajoblanco", "pisto", "migas", "gachas",
    "fabada", "marmitako", "txangurro", "calçots", "escalivada",
    "samfaina", "esqueixada", "trinxat", "porrusalda", "purrusalda",
    "zarangollo", "michirones", "atascaburras", "olla podrida",
    "cocido", "cocido madrileño", "cocido montañés", "olla gitana",
    "rabo de toro", "callos a la madrileña", "pollo al chilindron",
    "pollo en pepitoria", "perdiz escabechada", "conejo al ajillo",
    "pulpo a la gallega", "lacon con grelos", "caldo gallego",
    "empanada gallega", "tortilla espanola", "boquerones en vinagre",
    "anchoas en salazon", "bonito en escabeche", "ventresca",
    "rape", "lubina", "dorada", "boquerones", "anchoas", "pulpo",
    "mejillones", "almejas", "navajas", "berberechos", "centollo",
    "buey de mar", "nécora", "percebes", "carabineros", "cigalas",
    "langostinos", "vieiras", "zamburinas", "chipirones", "calamares",
    # Tecnicas / preparaciones en castellano
    "horno", "asado", "frito", "rebozado", "marinado", "adobo",
    "escabeche", "encurtido", "ahumado", "curado", "salazon",
    "salteado", "gratinado", "relleno", "envuelto", "empanado",
    # Salsas y aderezos hispanos
    "mayonesa", "alioli", "bechamel", "mojo", "mojo picon",
    "salsa romesco", "salsa verde", "salsa vizcaina", "salsa española",
    "vinagreta", "sofrito", "picada",
    # Desayunos / meriendas castellanos
    "desayuno", "merienda", "tostada", "tostada catalana",
    "pa amb tomaquet", "molletes", "torta", "regañas",
    # Bebidas tipicas
    "horchata", "limonada", "zumo", "agua de valencia", "sangria",
    "tinto de verano", "cafe bombon",
    # Variantes regionales y productos
    "andaluz", "valenciano", "catalan", "vasco", "gallego", "asturiano",
    "manchego", "extremeño", "murciano", "navarro", "aragones",
    "canario", "balear", "riojano",
    "miel", "azafran", "pimenton", "ñoras", "cominos", "laurel",
    "tomillo", "romero", "hierbabuena", "perejil", "cilantro",
    "almendra", "avellana", "pasas", "higos", "datiles",
]

RECIPES_PER_PAGE = 20
MAX_PAGES_PER_QUERY = 30           # techo: ~600 IDs por query antes de dedupe
FETCH_CONCURRENCY = 5              # peticiones concurrentes a get_recipe_details
DISCOVER_CONCURRENCY = 3           # paginaciones concurrentes

# Reintentos para robustez en corridas largas (toda la noche).
FETCH_MAX_RETRIES = 3
FETCH_BACKOFF_BASE = 4.0           # 4s, 12s, 36s aprox con jitter
PERSIST_BATCH_SIZE_DEFAULT = 25    # commit cada N recetas persistidas


def normalize(text: str) -> str:
    """Minusculas + sin tildes + trim. Suficiente para dedupe de ingredientes."""
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_only = "".join(c for c in nfkd if not unicodedata.combining(c))
    return ascii_only.lower().strip()


def to_jsonable(obj: Any) -> Any:
    """Convierte dataclasses anidados a estructuras serializables por json."""
    if is_dataclass(obj):
        return {k: to_jsonable(v) for k, v in asdict(obj).items()}
    if isinstance(obj, list):
        return [to_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    return obj


# ── 1. Descubrimiento de IDs ──────────────────────────────────────────────────

async def fetch_search_page(session: aiohttp.ClientSession, query: str, page: int) -> list[dict]:
    params = {"context": "recipes", "query": query, "page": page}
    async with session.get(SEARCH_URL, params=params, headers={"Accept": "application/json"}) as r:
        if r.status != 200:
            return []
        try:
            data = await r.json(content_type=None)
        except Exception:
            return []
        return data.get("data") or []


async def discover_query(
    session: aiohttp.ClientSession, query: str, sem: asyncio.Semaphore
) -> list[tuple[str, str]]:
    """Devuelve [(id, title)] para una query, paginando hasta agotar o tope."""
    found: list[tuple[str, str]] = []
    for page in range(1, MAX_PAGES_PER_QUERY + 1):
        async with sem:
            items = await fetch_search_page(session, query, page)
        if not items:
            break
        for it in items:
            rid = it.get("id")
            title = it.get("title", "")
            if rid and rid.startswith("r"):
                found.append((rid, title))
        if len(items) < RECIPES_PER_PAGE:
            break
    return found


async def discover_recipe_ids(target: int) -> list[str]:
    """Reparte queries y deduplica hasta alcanzar target IDs."""
    print(f"[discover] target={target} recetas, queries={len(VARIETY_QUERIES)}")
    sem = asyncio.Semaphore(DISCOVER_CONCURRENCY)
    seen: dict[str, str] = {}

    async with aiohttp.ClientSession() as session:
        tasks = [discover_query(session, q, sem) for q in VARIETY_QUERIES]
        for q, coro in zip(VARIETY_QUERIES, asyncio.as_completed(tasks)):
            results = await coro
            new = sum(1 for rid, _ in results if rid not in seen)
            for rid, title in results:
                seen.setdefault(rid, title)
            print(f"[discover] query='{q}': +{new} nuevos, total={len(seen)}")
            if len(seen) >= target:
                break

    ids = list(seen.keys())[:target]
    print(f"[discover] final: {len(ids)} IDs unicos")
    return ids


# ── 2. Fetch de detalles con login ────────────────────────────────────────────

async def fetch_one_detail(
    api: Cookidoo,
    http: aiohttp.ClientSession,
    rid: str,
    sem: asyncio.Semaphore,
    relogin_lock: asyncio.Lock,
) -> tuple[str, Any | None]:
    """Devuelve (motivo, receta). motivo in {'ok','lang','error'}.

    Pedimos el raw JSON para poder filtrar por `language`. El servidor devuelve
    la receta en su idioma nativo sin importar el path, asi que el mercado ES
    de Cookidoo trae recetas PT mezcladas que tenemos que descartar.

    Reintentos:
      - 401: re-login (serializado por relogin_lock) y reintenta.
      - 429 / 5xx: backoff exponencial con jitter.
      - resto de errores: hasta FETCH_MAX_RETRIES.
    """
    url = f"{api.api_endpoint}/recipes/recipe/es-ES/{rid}"
    last_err = None
    for attempt in range(FETCH_MAX_RETRIES + 1):
        async with sem:
            try:
                async with http.get(url, headers=api._api_headers) as r:
                    status = r.status
                    if status == 200:
                        raw = await r.json()
                        lang = (raw.get("language") or "").lower()
                        if lang != "es":
                            return ("lang", None)
                        return ("ok", cookidoo_recipe_details_from_json(raw, api.localization))
                    if status == 401:
                        # Token caducado: re-login (una vez aunque concurran muchas tasks)
                        async with relogin_lock:
                            try:
                                await api.login()
                                print(f"[fetch] re-login OK tras 401 en {rid}")
                            except Exception as e:
                                print(f"[fetch] re-login FALLO: {e!r}")
                                return ("error", None)
                        continue  # reintenta sin contar como retry "duro"
                    if status == 429 or 500 <= status < 600:
                        last_err = f"HTTP {status}"
                    else:
                        print(f"[fetch]  {rid}: HTTP {status}")
                        return ("error", None)
            except (CookidooAuthException, CookidooRequestException) as e:
                last_err = f"{e.__class__.__name__}: {e}"
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                last_err = f"net: {e!r}"
            except Exception as e:
                print(f"[fetch]  {rid}: ERROR inesperado {e!r}")
                return ("error", None)

        if attempt < FETCH_MAX_RETRIES:
            delay = FETCH_BACKOFF_BASE * (3 ** attempt) * (0.7 + random.random() * 0.6)
            await asyncio.sleep(delay)
        else:
            print(f"[fetch]  {rid}: agotados reintentos ({last_err})")
            return ("error", None)

    return ("error", None)


async def fetch_and_persist_streaming(
    ids: list[str],
    email: str,
    password: str,
    dsn: str,
    batch_size: int,
) -> tuple[int, int, int, int]:
    """Descarga + persiste en streaming, commiteando cada `batch_size` recetas.

    Devuelve (ok, lang_skipped, errors, persisted).
    """
    print(f"[fetch] login en Cookidoo (locale es-ES)...")
    ok = lang_skipped = errors = persisted = 0
    started = time.time()

    async with aiohttp.ClientSession() as http:
        api = Cookidoo(http, CookidooConfig(
            email=email, password=password, localization=SPAIN_LOCALE))
        await api.login()
        print(f"[fetch] login OK. Pipeline streaming: "
              f"{len(ids)} IDs, fetch_concurrency={FETCH_CONCURRENCY}, "
              f"batch_size={batch_size}")

        sem = asyncio.Semaphore(FETCH_CONCURRENCY)
        relogin_lock = asyncio.Lock()
        tasks = [fetch_one_detail(api, http, rid, sem, relogin_lock) for rid in ids]

        async with await psycopg.AsyncConnection.connect(dsn) as conn:
            buffer: list[Any] = []
            done = 0
            for coro in asyncio.as_completed(tasks):
                reason, r = await coro
                done += 1
                if reason == "ok":
                    ok += 1
                    buffer.append(r)
                elif reason == "lang":
                    lang_skipped += 1
                else:
                    errors += 1

                if len(buffer) >= batch_size:
                    persisted += await persist_batch(conn, buffer)
                    buffer.clear()

                if done % 25 == 0 or done == len(ids):
                    elapsed = time.time() - started
                    rate = done / elapsed if elapsed > 0 else 0
                    eta = (len(ids) - done) / rate if rate > 0 else 0
                    print(f"[fetch] {done}/{len(ids)}  "
                          f"ok={ok}  pt={lang_skipped}  err={errors}  "
                          f"persisted={persisted}  rate={rate:.1f}/s  ETA={eta/60:.1f} min")

            if buffer:
                persisted += await persist_batch(conn, buffer)
                buffer.clear()

    return ok, lang_skipped, errors, persisted


# ── 3. Persistencia en Postgres ───────────────────────────────────────────────

async def persist_one(cur: psycopg.AsyncCursor, r: Any) -> int:
    """Persiste UNA receta + sus links. Devuelve el numero de links creados."""
    raw_json = json.dumps(to_jsonable(r), ensure_ascii=False)
    await cur.execute(
        """
        INSERT INTO recipes (
            id, name, total_time, active_time, difficulty,
            serving_size, image_url, thumbnail_url, url, raw_json, fetched_at
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb, NOW())
        ON CONFLICT (id) DO UPDATE SET
            name = EXCLUDED.name,
            total_time = EXCLUDED.total_time,
            active_time = EXCLUDED.active_time,
            difficulty = EXCLUDED.difficulty,
            serving_size = EXCLUDED.serving_size,
            image_url = EXCLUDED.image_url,
            thumbnail_url = EXCLUDED.thumbnail_url,
            url = EXCLUDED.url,
            raw_json = EXCLUDED.raw_json,
            fetched_at = NOW()
        """,
        (
            r.id, r.name,
            getattr(r, "total_time", None),
            getattr(r, "active_time", None),
            getattr(r, "difficulty", None),
            getattr(r, "serving_size", None),
            getattr(r, "image", None),
            getattr(r, "thumbnail", None),
            getattr(r, "url", None),
            raw_json,
        ),
    )

    await cur.execute(
        "DELETE FROM recipe_ingredients WHERE recipe_id = %s", (r.id,)
    )
    n_links = 0
    for ing in (getattr(r, "ingredients", None) or []):
        name_raw = (ing.name or "").strip()
        if not name_raw:
            continue
        name_norm = normalize(name_raw)
        lemma = canonicalize(name_raw) or name_norm
        if not lemma:
            continue
        await cur.execute(
            """
            INSERT INTO ingredients (name_normalized, lemma_canonical, name_display)
            VALUES (%s, %s, %s)
            ON CONFLICT (lemma_canonical) DO UPDATE
                SET name_display = EXCLUDED.name_display
            RETURNING id
            """,
            (name_norm, lemma, name_raw),
        )
        row = await cur.fetchone()
        ing_id = row[0]
        await cur.execute(
            """
            INSERT INTO recipe_ingredients (recipe_id, ingredient_id, description)
            VALUES (%s, %s, %s)
            ON CONFLICT (recipe_id, ingredient_id) DO UPDATE
                SET description = EXCLUDED.description
            """,
            (r.id, ing_id, ing.description),
        )
        n_links += 1
    return n_links


async def persist_batch(conn: psycopg.AsyncConnection, batch: list[Any]) -> int:
    """Persiste un lote y commitea. Una receta fallida no tira el lote entero
    gracias a SAVEPOINTs. Devuelve el numero de recetas persistidas con exito.
    """
    if not batch:
        return 0
    persisted = 0
    total_links = 0
    async with conn.cursor() as cur:
        for r in batch:
            sp = f"sp_{r.id.replace('-', '_')}"
            try:
                await cur.execute(f"SAVEPOINT {sp}")
                links = await persist_one(cur, r)
                await cur.execute(f"RELEASE SAVEPOINT {sp}")
                persisted += 1
                total_links += links
            except Exception as e:
                # Rollback solo de esta receta y sigue con el resto del lote
                try:
                    await cur.execute(f"ROLLBACK TO SAVEPOINT {sp}")
                    await cur.execute(f"RELEASE SAVEPOINT {sp}")
                except Exception:
                    pass
                print(f"[db]  receta {getattr(r, 'id', '?')}: ERROR persistencia {e!r}")
    await conn.commit()
    print(f"[db] commit OK: +{persisted} recetas, +{total_links} links")
    return persisted


async def fetch_existing_ids(dsn: str) -> set[str]:
    """Lee los IDs ya persistidos para no re-descargarlos."""
    async with await psycopg.AsyncConnection.connect(dsn) as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT id FROM recipes")
            rows = await cur.fetchall()
    return {row[0] for row in rows}


# ── Main ──────────────────────────────────────────────────────────────────────

async def main_async(
    target: int,
    batch_size: int,
    skip_existing: bool,
) -> int:
    load_dotenv()
    email = os.getenv("COOKIDOO_EMAIL")
    password = os.getenv("COOKIDOO_PASSWORD")
    dsn = os.getenv("DATABASE_URL")
    if not (email and password and dsn):
        print("Falta .env con COOKIDOO_EMAIL / COOKIDOO_PASSWORD / DATABASE_URL")
        return 2

    t0 = time.time()
    # Oversample agresivo: el endpoint publico /search/es-ES NO filtra por idioma,
    # solo por mercado Iberia. Tras tener un buen catalogo ES (>2000), las nuevas
    # IDs descubiertas son mayoritariamente ro/de/en/pl/fr/pt y solo ~10% ES.
    # Pedimos x4 para tener margen de cribado.
    oversample = int(target * 4)
    ids = await discover_recipe_ids(oversample)
    if not ids:
        print("No se descubrieron IDs. Abortando.")
        return 1

    if skip_existing:
        existing = await fetch_existing_ids(dsn)
        before = len(ids)
        ids = [i for i in ids if i not in existing]
        print(f"[discover] skip-existing: {before} -> {len(ids)} IDs nuevos "
              f"({len(existing)} ya en BD)")
        if not ids:
            print("No hay IDs nuevos que descargar. Nada que hacer.")
            return 0

    # No truncamos a target aqui: el oversample esta dimensionado para que tras
    # el filtro PT queden ~target en ES. Con skip-existing puede quedar menos,
    # pero igualmente queremos persistir todo lo nuevo que se descubra.
    ok, lang_skipped, errors, persisted = await fetch_and_persist_streaming(
        ids, email, password, dsn, batch_size
    )
    elapsed = time.time() - t0
    print(f"\nOK: persistidas={persisted}  ok_fetch={ok}  pt_skip={lang_skipped}  "
          f"errors={errors}  tiempo={elapsed/60:.1f} min")
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--target", type=int, default=300,
                   help="Num. recetas objetivo (oversample x1.6 antes de filtrar PT)")
    p.add_argument("--batch-size", type=int, default=PERSIST_BATCH_SIZE_DEFAULT,
                   help=f"Commit cada N recetas (default {PERSIST_BATCH_SIZE_DEFAULT}). "
                        "Mas pequeno = mas seguro frente a fallos, mas overhead de commit.")
    p.add_argument("--skip-existing", action="store_true",
                   help="No re-descargar IDs ya presentes en la tabla recipes.")
    args = p.parse_args()
    return asyncio.run(main_async(args.target, args.batch_size, args.skip_existing))


if __name__ == "__main__":
    sys.exit(main())
