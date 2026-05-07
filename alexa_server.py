"""Servidor HTTP para testear el matching desde la Lambda de Alexa vía ngrok.

Endpoints:
  POST /match              {"ingredients": [...], "limit": N}
                           Lista ya troceada de ingredientes.

  POST /match-text         {"text": "...", "limit": N}
                           Frase libre (AMAZON.SearchQuery). Tokenización greedy.

  POST /match-and-save-text {"text": "...", "limit": N}
                           Como /match-text + añade la mejor receta a la colección
                           Cookidoo configurada en LISTA_ELEGIDA.

  POST /save               {"recipe_id": "r923814"}
                           Guarda una receta concreta (por ID) en LISTA_ELEGIDA.
                           Usado por el flujo de diálogo multi-turno de Alexa.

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

# Colección de Cookidoo donde se guardan las recetas elegidas. Hardcoded por
# ahora; en una versión multi-usuario sería un atributo del usuario.
LISTA_ELEGIDA = "DIETA ANDRES"


class MatchRequest(BaseModel):
    ingredients: list[str]
    limit: int = 20


class MatchTextRequest(BaseModel):
    text: str
    limit: int = 20


class SaveRequest(BaseModel):
    recipe_id: str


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
        http = aiohttp.ClientSession()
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


async def _add_recipe_to_lista(recipe_id: str, lista: str) -> dict[str, str]:
    """Añade `recipe_id` a la colección `lista`. Reintenta una vez tras AuthException."""
    rid = recipe_id if recipe_id.startswith("r") else f"r{recipe_id}"

    async def _do():
        api = await _get_cookidoo()
        collections = await api.get_custom_collections()
        target = next((c for c in collections if c.name == lista), None)
        if target is None:
            raise RuntimeError(f"Colección '{lista}' no encontrada en la cuenta")
        await api.add_recipes_to_custom_collection(target.id, [rid])
        return {"collection_id": target.id, "collection_name": target.name, "recipe_id": rid}

    try:
        return await _do()
    except CookidooAuthException:
        print("[cookidoo] token caducado, re-login")
        await _drop_cookidoo()
        return await _do()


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
    results, info = await asyncio.to_thread(match_recipes, conn, matched, req.limit)

    combined_not_found = list(not_found)
    for nf in info.not_found:
        if nf not in combined_not_found:
            combined_not_found.append(nf)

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
    print(f"[cookidoo] añadiendo mejor receta {best.recipe_id} ({best.name!r}) a {LISTA_ELEGIDA!r}...")
    try:
        info_save = await _add_recipe_to_lista(best.recipe_id, LISTA_ELEGIDA)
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
    print(f"POST /save  recipe_id={req.recipe_id!r}")
    print(f"  -> guardando en '{LISTA_ELEGIDA}'...")
    try:
        info = await _add_recipe_to_lista(req.recipe_id, LISTA_ELEGIDA)
        print(f"  -> OK: {info}")
        print("=" * 72)
        return {"saved": info, "save_error": None}
    except (CookidooRequestException, RuntimeError) as e:
        print(f"  -> error: {e}")
        print("=" * 72)
        return {"saved": None, "save_error": str(e)}


@app.get("/health")
async def health():
    return {"ok": True}


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    uvicorn.run("alexa_server:app", host="0.0.0.0", port=8000, reload=False)
