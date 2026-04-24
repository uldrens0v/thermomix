"""Servidor HTTP para testear el matching desde la Lambda de Alexa vía ngrok.

Flujo:
    Alexa skill -> Lambda -> POST http://<ngrok>.ngrok.io/match
    body JSON: {"ingredients": ["pollo", "garbanzos", "cebolla"]}

Respuesta JSON:
    {
      "query": {"original": [...], "lemmas": [...], "trgm_fallbacks": {...}, "not_found": [...]},
      "results": [{"recipe_id": "...", "name": "...", "score": 3.0, "matched_count": 3}, ...]
    }

Arrancar:
    python alexa_server.py
    (en otra terminal)  ngrok http 8000
"""
from __future__ import annotations

import asyncio
import os
import sys
from contextlib import asynccontextmanager
from typing import Any

import psycopg
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from match_engine import match_recipes


class MatchRequest(BaseModel):
    ingredients: list[str]
    limit: int = 20


_conn_holder: dict[str, psycopg.Connection] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise RuntimeError("Falta DATABASE_URL en .env")
    conn = psycopg.connect(dsn)
    _conn_holder["conn"] = conn
    print(f"[db] conectado a {dsn.split('@')[-1]}")
    try:
        yield
    finally:
        conn.close()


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


@app.get("/health")
async def health():
    return {"ok": True}


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    uvicorn.run("alexa_server:app", host="0.0.0.0", port=8000, reload=False)
