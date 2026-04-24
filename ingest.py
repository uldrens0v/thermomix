"""Ingesta de recetas Cookidoo -> PostgreSQL.

Flujo:
  1. Descubre IDs de receta via endpoint publico de busqueda (sin login)
     con queries variadas para cubrir diferentes categorias.
  2. Se loguea en Cookidoo y descarga detalles (ingredientes, tiempos, etc.)
     usando la libreria cookidoo-api.
  3. Persiste en Postgres normalizando ingredientes (tabla catalogo + junction).

Uso:
    python ingest.py                # 300 recetas
    python ingest.py --target 50    # prueba rapida
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import selectors
import sys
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

# Queries variadas para cubrir distintas categorias / ingredientes principales.
# Se pagina cada una hasta que no devuelve nada o hasta alcanzar el target global.
VARIETY_QUERIES: list[str] = [
    "pollo", "ternera", "cerdo", "pescado", "marisco",
    "pasta", "arroz", "pan", "pizza", "hamburguesa",
    "ensalada", "sopa", "crema", "salsa", "tortilla",
    "verdura", "legumbre", "patata", "huevo", "queso",
    "postre", "tarta", "galleta", "chocolate", "bizcocho",
    "cordero", "atun", "salmon", "setas", "vegetariano",
]

RECIPES_PER_PAGE = 20
MAX_PAGES_PER_QUERY = 10           # tope defensivo
FETCH_CONCURRENCY = 5              # peticiones concurrentes a get_recipe_details
DISCOVER_CONCURRENCY = 3           # paginaciones concurrentes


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
) -> tuple[str, Any | None]:
    """Devuelve (motivo, receta). motivo in {'ok','lang','error'}.

    Pedimos el raw JSON para poder filtrar por `language`. El servidor devuelve
    la receta en su idioma nativo sin importar el path, asi que el mercado ES
    de Cookidoo trae recetas PT mezcladas que tenemos que descartar.
    """
    url = f"{api.api_endpoint}/recipes/recipe/es-ES/{rid}"
    async with sem:
        try:
            async with http.get(url, headers=api._api_headers) as r:
                if r.status != 200:
                    print(f"[fetch]  {rid}: HTTP {r.status}")
                    return ("error", None)
                raw = await r.json()
            lang = (raw.get("language") or "").lower()
            if lang != "es":
                return ("lang", None)
            return ("ok", cookidoo_recipe_details_from_json(raw, api.localization))
        except (CookidooAuthException, CookidooRequestException) as e:
            print(f"[fetch]  {rid}: ERROR {e.__class__.__name__}: {e}")
            return ("error", None)
        except Exception as e:
            print(f"[fetch]  {rid}: ERROR inesperado {e!r}")
            return ("error", None)


async def fetch_details(ids: list[str], email: str, password: str) -> list[Any]:
    print(f"[fetch] login en Cookidoo (locale es-ES)...")
    async with aiohttp.ClientSession() as http:
        api = Cookidoo(http, CookidooConfig(
            email=email, password=password, localization=SPAIN_LOCALE))
        await api.login()
        print(f"[fetch] login OK. Descargando {len(ids)} recetas (concurrencia={FETCH_CONCURRENCY})")

        sem = asyncio.Semaphore(FETCH_CONCURRENCY)
        tasks = [fetch_one_detail(api, http, rid, sem) for rid in ids]
        results: list[Any] = []
        skipped_lang = 0
        errors = 0
        done = 0
        for coro in asyncio.as_completed(tasks):
            reason, r = await coro
            done += 1
            if reason == "ok":
                results.append(r)
            elif reason == "lang":
                skipped_lang += 1
            else:
                errors += 1
            if done % 25 == 0 or done == len(ids):
                print(f"[fetch] progreso: {done}/{len(ids)} "
                      f"(ok={len(results)}, lang!=es={skipped_lang}, err={errors})")
        return results


# ── 3. Persistencia en Postgres ───────────────────────────────────────────────

async def persist(recipes: list[Any], dsn: str) -> None:
    print(f"[db] conectando a Postgres...")
    inserted_recipes = 0
    inserted_links = 0
    async with await psycopg.AsyncConnection.connect(dsn) as conn:
        async with conn.cursor() as cur:
            for r in recipes:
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
                inserted_recipes += 1

                # limpiar links viejos para upsert limpio
                await cur.execute(
                    "DELETE FROM recipe_ingredients WHERE recipe_id = %s", (r.id,)
                )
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
                    inserted_links += 1
        await conn.commit()
    print(f"[db] upsert recetas: {inserted_recipes}")
    print(f"[db] enlaces receta-ingrediente: {inserted_links}")


# ── Main ──────────────────────────────────────────────────────────────────────

async def main_async(target: int) -> int:
    load_dotenv()
    email = os.getenv("COOKIDOO_EMAIL")
    password = os.getenv("COOKIDOO_PASSWORD")
    dsn = os.getenv("DATABASE_URL")
    if not (email and password and dsn):
        print("Falta .env con COOKIDOO_EMAIL / COOKIDOO_PASSWORD / DATABASE_URL")
        return 2

    # Oversample: muchas recetas vienen en PT y las filtramos, hay que pedir mas
    # IDs para alcanzar el target final de recetas en espanol.
    oversample = int(target * 1.6)
    ids = await discover_recipe_ids(oversample)
    if not ids:
        print("No se descubrieron IDs. Abortando.")
        return 1

    details = await fetch_details(ids, email, password)
    if not details:
        print("No se obtuvieron detalles. Abortando.")
        return 1

    details = details[:target]
    await persist(details, dsn)
    print(f"\nOK: {len(details)} recetas persistidas.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--target", type=int, default=300, help="Num. recetas objetivo")
    args = p.parse_args()
    return asyncio.run(main_async(args.target))


if __name__ == "__main__":
    sys.exit(main())
