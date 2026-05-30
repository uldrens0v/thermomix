"""Servidor HTTP para testear el matching desde la Lambda de Alexa vía ngrok.

Endpoints:
  POST /match              {"ingredients": [...], "limit": N}
                           Lista ya troceada de ingredientes.

  POST /match-text         {"text": "...", "limit": N}
                           Frase libre (AMAZON.SearchQuery). Tokenización greedy.

  GET  /collections        Devuelve todas las colecciones custom del usuario Cookidoo.

  POST /save               {"recipe_id": "r923814", "collection_name": "DIETA ANDRES",
                            "create_if_missing": false}
                           Guarda receta en la colección indicada. Si no existe y
                           create_if_missing=true, la crea. Si no existe y
                           create_if_missing=false, devuelve save_error="collection_not_found"
                           y la lista de colecciones disponibles en available_collections.
                           Usado por el flujo multi-turno de Alexa (session attributes).

  POST /match-and-save-text {"text": "...", "limit": N}  [LEGACY]
                           Como /match-text + añade results[0] a DIETA ANDRES hardcoded.
                           Usar /match-text + /save en flujos nuevos.

Arrancar:
    python alexa_server.py
    (en otra terminal)  ngrok http 8000
"""
from __future__ import annotations

import asyncio
import os
import re
import sys
import unicodedata
from contextlib import asynccontextmanager
from typing import Any

import aiohttp
import psycopg
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from cookidoo_api import Cookidoo, CookidooConfig
from cookidoo_api.exceptions import CookidooAuthException, CookidooRequestException
from cookidoo_api.types import CookidooLocalizationConfig

from match_engine import QueryInfo, match_recipes
from normalize import canonicalize


SPAIN_LOCALE = CookidooLocalizationConfig(
    country_code="es",
    language="es-ES",
    url="https://cookidoo.es/foundation/es-ES",
)

# Colección legacy para /match-and-save-text (flujo antiguo one-shot).
_LEGACY_LISTA = "DIETA ANDRES"


class MatchRequest(BaseModel):
    ingredients: list[str]
    limit: int = 20


class MatchTextRequest(BaseModel):
    text: str
    limit: int = 20
    offset: int = 0


class SaveRequest(BaseModel):
    recipe_id: str
    collection_name: str
    create_if_missing: bool = False


class CollectionNotFound(Exception):
    def __init__(self, name: str, available: list[dict[str, str]]) -> None:
        super().__init__(name)
        self.name = name
        self.available = available


# Palabras de relleno que nunca pueden ser un ingrediente. Se descartan solo
# cuando quedan "sueltas" tras el matching greedy. NO incluir "de": forma parte
# de compuestos preservados ("caldo de pollo", "aceite de oliva", ...).
_STOP_WORDS: set[str] = {
    "y", "e", "o", "u", "con", "sin", "tengo", "tenemos", "hay", "tambien",
    "ademas", "quiero", "por", "favor", "busca", "buscame", "dame", "que",
    "puedo", "cocinar", "hacer", "preparar", "receta", "recetas", "algo",
}

_MAX_NGRAM = 5  # "aceite de pepita de uva" son 5 tokens — la cota superior.

_conn_holder: dict[str, Any] = {}
_cookidoo_lock = asyncio.Lock()


async def _get_cookidoo() -> Cookidoo:
    """Login perezoso. Reutiliza la sesión hasta que caduca el token."""
    async with _cookidoo_lock:
        if "cookidoo" in _conn_holder:
            return _conn_holder["cookidoo"]
        email = os.getenv("COOKIDOO_EMAIL")
        password = os.getenv("COOKIDOO_PASSWORD")
        if not email or not password:
            raise RuntimeError("Faltan COOKIDOO_EMAIL/PASSWORD en .env")
        # cookidoo-api >=0.17.1 usa flujo OAuth2 de navegador (Vorwerk deshabilito
        # el password grant). El nuevo login retiene cookies cross-domain, lo que
        # exige un CookieJar(unsafe=True); sin el, login() no persiste la sesion.
        http = aiohttp.ClientSession(cookie_jar=aiohttp.CookieJar(unsafe=True))
        api = Cookidoo(http, CookidooConfig(
            email=email, password=password, localization=SPAIN_LOCALE))
        await api.login()
        print(f"[cookidoo] login OK ({email})")
        _conn_holder["cookidoo"] = api
        _conn_holder["cookidoo_http"] = http
        return api


async def _drop_cookidoo() -> None:
    """Cierra la sesión cacheada para forzar un re-login en la próxima llamada."""
    async with _cookidoo_lock:
        http = _conn_holder.pop("cookidoo_http", None)
        _conn_holder.pop("cookidoo", None)
        if http is not None:
            await http.close()


def _norm_collection_name(s: str) -> str:
    """Normaliza nombre de colección para comparación: minúsculas y sin tildes."""
    nfkd = unicodedata.normalize("NFKD", s)
    ascii_s = "".join(c for c in nfkd if not unicodedata.combining(c))
    return ascii_s.lower().strip()


async def _add_recipe_to_collection(
    recipe_id: str,
    collection_name: str,
    create_if_missing: bool = False,
) -> dict[str, str]:
    """Añade `recipe_id` a `collection_name`. Reintenta una vez tras AuthException.

    Lanza CollectionNotFound (con la lista de colecciones disponibles) si el nombre
    no coincide con ninguna colección y create_if_missing es False.
    Si create_if_missing es True crea la colección antes de añadir.
    """
    rid = recipe_id if recipe_id.startswith("r") else f"r{recipe_id}"
    norm_name = _norm_collection_name(collection_name)

    async def _do():
        api = await _get_cookidoo()
        collections = await api.get_custom_collections()
        target = next((c for c in collections if _norm_collection_name(c.name) == norm_name), None)
        if target is None:
            if create_if_missing:
                print(f"[cookidoo] creando coleccion '{collection_name}'...")
                target = await api.add_custom_collection(collection_name)
            else:
                available = [{"id": c.id, "name": c.name} for c in collections]
                raise CollectionNotFound(collection_name, available)
        await api.add_recipes_to_custom_collection(target.id, [rid])
        return {"collection_id": target.id, "collection_name": target.name, "recipe_id": rid}

    try:
        return await _do()
    except CookidooAuthException:
        print("[cookidoo] token caducado, re-login")
        await _drop_cookidoo()
        return await _do()
    except (RuntimeError, aiohttp.ClientError) as e:
        # En Lambda la ClientSession cacheada puede morir entre invocaciones
        # ("Session is closed", "Connector is closed", etc.). Re-login y reintenta.
        if "closed" in str(e).lower() or isinstance(e, aiohttp.ClientError):
            print(f"[cookidoo] sesion HTTP muerta ({e}), re-login")
            await _drop_cookidoo()
            return await _do()
        raise


async def _add_recipe_to_lista(recipe_id: str, lista: str) -> dict[str, str]:
    """Wrapper legacy usado por /match-and-save-text. Usar _add_recipe_to_collection en código nuevo."""
    return await _add_recipe_to_collection(recipe_id, lista, create_if_missing=False)


def _strip_accents(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _tokenize(text: str) -> list[str]:
    """Minúsculas, sin tildes, solo letras. Conserva 'ñ'."""
    s = _strip_accents(text.lower().strip())
    return re.findall(r"[a-zñ]+", s)


def _load_known_lemmas(conn: psycopg.Connection) -> set[str]:
    with conn.cursor() as cur:
        cur.execute("SELECT lemma_canonical FROM ingredients")
        return {r[0] for r in cur.fetchall()}


# SQL de upsert: una fila por token. Reaparecer incrementa el contador y refresca
# la ultima frase/origen. El indice ix_not_found_hits ordena por frecuencia.
_NOT_FOUND_UPSERT = """
    INSERT INTO not_found (token, last_query, source)
    VALUES (%s, %s, %s)
    ON CONFLICT (token) DO UPDATE
    SET hit_count  = not_found.hit_count + 1,
        last_query = EXCLUDED.last_query,
        source     = EXCLUDED.source,
        last_seen  = NOW()
"""


def _log_not_found(
    conn: psycopg.Connection,
    tokens: list[str],
    query_text: str,
    source: str,
) -> None:
    """Registra tokens no reconocidos en la tabla `not_found` (upsert por token).

    Best-effort: cualquier fallo se traga (con rollback) para no romper la
    respuesta al usuario. La observabilidad nunca debe degradar el servicio.
    """
    if not tokens:
        return
    try:
        with conn.cursor() as cur:
            for tok in tokens:
                cur.execute(_NOT_FOUND_UPSERT, (tok, query_text, source))
        conn.commit()
    except Exception as e:  # noqa: BLE001 - logging best-effort
        try:
            conn.rollback()
        except Exception:
            pass
        print(f"[not_found] no se pudo registrar {tokens}: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise RuntimeError("Falta DATABASE_URL en .env")
    conn = psycopg.connect(dsn)
    _conn_holder["conn"] = conn
    _conn_holder["known"] = _load_known_lemmas(conn)
    print(f"[db] conectado a {dsn.split('@')[-1]}")
    print(f"[db] {len(_conn_holder['known'])} lemmas en catálogo")
    try:
        yield
    finally:
        conn.close()
        http = _conn_holder.pop("cookidoo_http", None)
        if http is not None:
            await http.close()


app = FastAPI(lifespan=lifespan)


def _print_incoming(raw_body: bytes, payload: dict[str, Any], client: str) -> None:
    print()
    print("=" * 72)
    print(f"POST /match  desde {client}")
    print("-" * 72)
    print(f"raw body: {raw_body.decode('utf-8', errors='replace')}")
    print(f"ingredients: {payload.get('ingredients')}")
    print(f"limit: {payload.get('limit', 20)}")


def _print_results(results, info) -> None:
    n = len(info.lemmas)
    print("-" * 72)
    if info.trgm_fallbacks:
        for orig, resolved in info.trgm_fallbacks.items():
            print(f"  [trgm] '{orig}' -> '{resolved}'")
    if info.not_found:
        print(f"  [no encontrado] {', '.join(info.not_found)}")
    print(f"  Buscando: {', '.join(info.lemmas) or '(ninguno)'}")

    if not results:
        print("  Sin resultados.")
        print("=" * 72)
        return

    print(f"  {len(results)} receta(s) encontrada(s)")
    from collections import defaultdict
    by_count: dict[int, list] = defaultdict(list)
    for r in results:
        by_count[r.matched_count].append(r)
    for count in sorted(by_count.keys(), reverse=True):
        tag = "TOTAL" if count == n else f"{count}/{n}"
        print(f"  [{tag} ingrediente(s) matcheados]")
        for r in by_count[count]:
            print(f"    {r.recipe_id}  score={r.score:.1f}  {r.name}")
    print("=" * 72)


@app.post("/match")
async def match_endpoint(request: Request):
    raw = await request.body()
    try:
        payload = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"JSON inválido: {e}")

    try:
        req = MatchRequest(**payload)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    client = f"{request.client.host}:{request.client.port}" if request.client else "?"
    _print_incoming(raw, payload, client)

    conn = _conn_holder["conn"]
    # match_recipes es síncrono (psycopg sync); lo sacamos del event loop
    results, info = await asyncio.to_thread(match_recipes, conn, req.ingredients, req.limit)

    _print_results(results, info)

    await asyncio.to_thread(
        _log_not_found, conn, info.not_found, " ".join(req.ingredients), "/match"
    )

    return {
        "query": {
            "original": info.original,
            "lemmas": info.lemmas,
            "trgm_fallbacks": info.trgm_fallbacks,
            "not_found": info.not_found,
        },
        "results": [
            {
                "recipe_id": r.recipe_id,
                "name": r.name,
                "score": r.score,
                "matched_count": r.matched_count,
            }
            for r in results
        ],
    }


def _greedy_ngram_match(
    tokens: list[str],
    known: set[str],
) -> tuple[list[str], list[str]]:
    """Matching greedy por n-gramas contra el catálogo de lemmas.

    Para cada posición del texto prueba n-gramas de longitud decreciente
    (_MAX_NGRAM..1), canonicaliza cada candidato y acepta el primero que
    exista en `known`. Consume esos tokens y sigue.

    Ejemplo: 'tengo pollo garbanzos y pimiento rojo' con
    MAX_NGRAM=5 produce ['pollo', 'garbanzo', 'pimiento rojo'] y descarta
    'tengo' / 'y' como stop-words.
    """
    matched: list[str] = []
    not_found: list[str] = []
    n = len(tokens)
    i = 0
    while i < n:
        hit: tuple[str, int] | None = None
        max_size = min(_MAX_NGRAM, n - i)
        for size in range(max_size, 0, -1):
            candidate = " ".join(tokens[i : i + size])
            canon = canonicalize(candidate)
            if canon and canon in known:
                hit = (canon, size)
                break
        if hit is not None:
            matched.append(hit[0])
            i += hit[1]
        else:
            if tokens[i] not in _STOP_WORDS:
                not_found.append(tokens[i])
            i += 1
    return matched, not_found


async def _run_match_text(req: MatchTextRequest, raw: bytes, client: str, route: str):
    """Lógica común a /match-text y /match-and-save-text.

    Devuelve (response_dict, results_list). `results_list` es la lista de
    MatchResult tal cual la dio match_recipes, útil si el caller necesita el
    mejor para acciones posteriores (p. ej. añadir a Cookidoo).
    """
    tokens = _tokenize(req.text)
    known: set[str] = _conn_holder["known"]
    matched, not_found = _greedy_ngram_match(tokens, known)

    # Dedupe preservando orden.
    seen: set[str] = set()
    dedup: list[str] = []
    for m in matched:
        if m not in seen:
            seen.add(m)
            dedup.append(m)
    matched = dedup

    print()
    print("=" * 72)
    print(f"POST {route}  desde {client}")
    print("-" * 72)
    print(f"raw body: {raw.decode('utf-8', errors='replace')}")
    print(f"text: {req.text!r}")
    print(f"tokens: {tokens}")
    print(f"-> matched: {matched}")
    if not_found:
        print(f"-> no reconocidos: {not_found}")

    if not matched:
        print("  Sin lemmas reconocibles → sin búsqueda.")
        print("=" * 72)
        await asyncio.to_thread(
            _log_not_found, _conn_holder["conn"], not_found, req.text, route
        )
        return {
            "query": {
                "text": req.text,
                "matched": [],
                "not_found": not_found,
                "lemmas": [],
                "trgm_fallbacks": {},
            },
            "results": [],
        }, []

    conn = _conn_holder["conn"]
    offset = max(0, getattr(req, "offset", 0) or 0)
    # Pedimos uno extra para detectar si hay siguiente pagina sin tener que
    # contar el total real (que match_recipes no expone).
    fetch_total = req.limit + offset + 1
    results_all, info = await asyncio.to_thread(match_recipes, conn, matched, fetch_total)
    has_more = len(results_all) > offset + req.limit
    results = results_all[offset:offset + req.limit]

    combined_not_found = list(not_found)
    for nf in info.not_found:
        if nf not in combined_not_found:
            combined_not_found.append(nf)

    await asyncio.to_thread(
        _log_not_found, conn, combined_not_found, req.text, route
    )

    merged_info = QueryInfo(
        original=[req.text], lemmas=info.lemmas,
        trgm_fallbacks=info.trgm_fallbacks, not_found=combined_not_found,
    )
    _print_results(results, merged_info)

    response = {
        "query": {
            "text": req.text,
            "matched": matched,
            "not_found": combined_not_found,
            "lemmas": info.lemmas,
            "trgm_fallbacks": info.trgm_fallbacks,
            "offset": offset,
            "limit": req.limit,
            "has_more": has_more,
        },
        "results": [
            {
                "recipe_id": r.recipe_id,
                "name": r.name,
                "score": r.score,
                "matched_count": r.matched_count,
            }
            for r in results
        ],
    }
    return response, results


def _parse_match_text_request(payload: dict[str, Any]) -> MatchTextRequest:
    try:
        return MatchTextRequest(**payload)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/match-text")
async def match_text_endpoint(request: Request):
    raw = await request.body()
    try:
        payload = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"JSON inválido: {e}")

    req = _parse_match_text_request(payload)
    client = f"{request.client.host}:{request.client.port}" if request.client else "?"
    response, _ = await _run_match_text(req, raw, client, "/match-text")
    return response


@app.post("/match-and-save-text")
async def match_and_save_text_endpoint(request: Request):
    raw = await request.body()
    try:
        payload = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"JSON inválido: {e}")

    req = _parse_match_text_request(payload)
    client = f"{request.client.host}:{request.client.port}" if request.client else "?"
    response, results = await _run_match_text(req, raw, client, "/match-and-save-text")

    if not results:
        response["saved"] = None
        response["save_error"] = "no_results"
        return response

    best = results[0]
    print(f"[cookidoo] añadiendo mejor receta {best.recipe_id} ({best.name!r}) a {_LEGACY_LISTA!r}...")
    try:
        info_save = await _add_recipe_to_lista(best.recipe_id, _LEGACY_LISTA)
        print(f"[cookidoo] OK -> {info_save}")
        response["saved"] = {
            "recipe_id": best.recipe_id,
            "recipe_name": best.name,
            "collection_name": info_save["collection_name"],
            "collection_id": info_save["collection_id"],
        }
        response["save_error"] = None
    except (CookidooRequestException, RuntimeError) as e:
        print(f"[cookidoo] error: {e}")
        response["saved"] = None
        response["save_error"] = str(e)
    print("=" * 72)
    return response


@app.post("/save")
async def save_endpoint(req: SaveRequest):
    print()
    print("=" * 72)
    print(f"POST /save  recipe_id={req.recipe_id!r}  collection={req.collection_name!r}  create={req.create_if_missing}")
    try:
        info = await _add_recipe_to_collection(req.recipe_id, req.collection_name, req.create_if_missing)
        print(f"  -> OK: {info}")
        print("=" * 72)
        return {"saved": info, "save_error": None, "available_collections": None}
    except CollectionNotFound as e:
        print(f"  -> coleccion no encontrada: {e.name!r}")
        print("=" * 72)
        return {"saved": None, "save_error": "collection_not_found", "available_collections": e.available}
    except (CookidooRequestException, RuntimeError) as e:
        print(f"  -> error: {e}")
        print("=" * 72)
        return {"saved": None, "save_error": str(e), "available_collections": None}


@app.get("/recipe/{recipe_id}/ingredients")
async def recipe_ingredients_endpoint(recipe_id: str, exclude: str = "", limit: int = 6):
    """Devuelve los ingredientes de una receta excluyendo los lemmas indicados.

    - `exclude`: CSV de lemmas canonicos a omitir (los ya mencionados por el usuario).
    - `limit`: maximo de ingredientes en `ingredients`. El resto se cuenta en `remaining_count`.
    """
    excluded = {x.strip().lower() for x in exclude.split(",") if x.strip()}
    conn: psycopg.Connection = _conn_holder["conn"]
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT i.lemma_canonical, i.name_display
            FROM recipe_ingredients ri
            JOIN ingredients i ON ri.ingredient_id = i.id
            WHERE ri.recipe_id = %s
            ORDER BY i.name_display
            """,
            (recipe_id,),
        )
        rows = cur.fetchall()
    def _clean(name: str) -> str:
        # Quita prefijos "de " / "del " / "de la " / "de los " / "de las "
        return re.sub(r"^(de\s+(la\s+|los\s+|las\s+|el\s+)?|del\s+)", "", name, flags=re.IGNORECASE).strip()

    filtered = [(lemma, _clean(name)) for lemma, name in rows if lemma not in excluded]
    shown = filtered[:limit]
    return {
        "recipe_id": recipe_id,
        "ingredients": [{"lemma": l, "name": n} for l, n in shown],
        "remaining_count": max(0, len(filtered) - len(shown)),
        "excluded_count": len(rows) - len(filtered),
        "total": len(rows),
    }


@app.get("/collections")
async def collections_endpoint():
    print()
    print("=" * 72)
    print("GET /collections")
    try:
        api = await _get_cookidoo()
        cols = await api.get_custom_collections()
    except (CookidooAuthException, RuntimeError, aiohttp.ClientError) as e:
        if isinstance(e, CookidooAuthException) or "closed" in str(e).lower() or isinstance(e, aiohttp.ClientError):
            await _drop_cookidoo()
            api = await _get_cookidoo()
            cols = await api.get_custom_collections()
        else:
            raise
    result = [{"id": c.id, "name": c.name} for c in cols]
    print(f"  -> {len(result)} colecciones")
    print("=" * 72)
    return {"collections": result}


@app.get("/health")
async def health():
    return {"ok": True}


# Entry point para AWS Lambda (Mangum envuelve la ASGI app).
# En local se sigue usando uvicorn directamente — esta línea no interfiere.
try:
    from mangum import Mangum
    handler = Mangum(app)
except ImportError:
    pass  # mangum no instalado en local sin pip install mangum

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    uvicorn.run("alexa_server:app", host="0.0.0.0", port=8000, reload=False)
