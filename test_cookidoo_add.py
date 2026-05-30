"""Prueba manual: login en Cookidoo, busca la colección 'DIETA ANDRES'
y añade una receta de prueba. Sirve para validar el flujo antes de
integrarlo en alexa_server.py.

Uso:
    python test_cookidoo_add.py             # solo lista colecciones
    python test_cookidoo_add.py r119047     # añade esa receta a DIETA ANDRES
"""
from __future__ import annotations

import asyncio
import os
import sys

import aiohttp
from dotenv import load_dotenv

from cookidoo_api import Cookidoo, CookidooConfig
from cookidoo_api.types import CookidooLocalizationConfig

SPAIN_LOCALE = CookidooLocalizationConfig(
    country_code="es",
    language="es-ES",
    url="https://cookidoo.es/foundation/es-ES",
)

LISTA_ELEGIDA = "DIETA ANDRES"


async def main(recipe_id: str | None) -> int:
    load_dotenv()
    email = os.getenv("COOKIDOO_EMAIL")
    password = os.getenv("COOKIDOO_PASSWORD")
    if not email or not password:
        print("Faltan COOKIDOO_EMAIL / COOKIDOO_PASSWORD en .env")
        return 2

    # cookidoo-api >=0.17.1 usa flujo OAuth2 de navegador (cookies cross-domain);
    # requiere CookieJar(unsafe=True), si no el login no retiene las cookies de sesion.
    async with aiohttp.ClientSession(cookie_jar=aiohttp.CookieJar(unsafe=True)) as http:
        api = Cookidoo(http, CookidooConfig(
            email=email, password=password, localization=SPAIN_LOCALE))
        print(f"[login] como {email} ...")
        await api.login()
        print("[login] OK")

        collections = await api.get_custom_collections()
        print(f"[colecciones] {len(collections)} encontradas:")
        for c in collections:
            print(f"  - id={c.id!r}  name={c.name!r}")

        target = next((c for c in collections if c.name == LISTA_ELEGIDA), None)
        if not target:
            print(f"[error] no existe la colección {LISTA_ELEGIDA!r}")
            return 1
        print(f"[match] colección {LISTA_ELEGIDA!r} -> id={target.id}")

        if not recipe_id:
            print("(no se ha pasado recipe_id, no se añade nada)")
            return 0

        rid = recipe_id if recipe_id.startswith("r") else f"r{recipe_id}"
        print(f"[add] añadiendo {rid} a {LISTA_ELEGIDA} ({target.id}) ...")
        result = await api.add_recipes_to_custom_collection(target.id, [rid])
        print(f"[add] OK. Colección ahora tiene {len(result.recipes) if hasattr(result, 'recipes') else '?'} elementos")
        print(f"      respuesta: {result!r}")

    return 0


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    rid = sys.argv[1] if len(sys.argv) > 1 else None
    sys.exit(asyncio.run(main(rid)))
