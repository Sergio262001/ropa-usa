"""Buscador sano y gratuito de precios oficiales en Colombia.

Consulta sin pagar APIs:
1. Caché local en SQLite (24h) para evitar peticiones repetidas.
2. Endpoint público de búsqueda de MercadoLibre Colombia (api.mercadolibre.com/sites/MCO/search)
   priorizando tiendas oficiales y filtrando atípicos con mediana robusta.
3. Respaldo en tabla de modelos oficiales (fixtures/catalogo_co.json -> modelos_oficiales_co)
   y categoría/marca si no hay conexión o resultados suficientes.
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
import urllib.parse
import urllib.request
from typing import Callable, Dict, List, Optional

from app import catalog
from app.engine import market_median

USER_AGENT = "RopaUSA-ColombiaMarket/1.0 (+https://github.com/ropa-usa)"
MCO_SEARCH_URL = "https://api.mercadolibre.com/sites/MCO/search"
CACHE_TTL_SEC = 86400  # 24 horas

_NOISE_WORDS = re.compile(
    r"\b(men'?s|women'?s|unisex|big kids'?|little kids'?|grade school|shoes?|sneakers?|"
    r"running|basketball|training|lifestyle|originals|casual|tenis|zapatillas)\b",
    re.IGNORECASE,
)


def clean_query(brand: str, model_or_title: str, sku: Optional[str] = None) -> str:
    """Construye una consulta limpia para buscar el modelo exacto en Colombia."""
    if sku and re.match(r"^[A-Z0-9]{4,10}-[A-Z0-9]{2,5}$", sku.strip().upper()):
        return f"{brand} {sku.strip().upper()}"
    cleaned = _NOISE_WORDS.sub(" ", model_or_title or "")
    cleaned = re.sub(r"[^a-zA-Z0-9\s'-]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if brand and brand.lower() not in cleaned.lower():
        cleaned = f"{brand} {cleaned}".strip()
    return cleaned[:80]


def _default_mco_fetch(query: str, timeout: int = 5) -> dict:
    params = urllib.parse.urlencode({"q": query, "condition": "new", "limit": 15})
    req = urllib.request.Request(
        f"{MCO_SEARCH_URL}?{params}",
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def _extract_mco_prices(payload: dict, brand: str) -> Dict[str, object]:
    """Extrae precios COP de MercadoLibre CO priorizando tiendas oficiales."""
    official_prices: List[float] = []
    market_prices: List[float] = []
    brand_low = (brand or "").lower()

    for item in payload.get("results", []):
        price = item.get("price")
        currency = item.get("currency_id", "COP")
        title = str(item.get("title", "")).lower()
        if not isinstance(price, (int, float)) or price <= 50000 or currency != "COP":
            continue
        if brand_low and brand_low not in title and not (brand_low == "jordan" and "nike" in title):
            continue
        is_official_store = bool(item.get("official_store_id"))
        official_name = str(item.get("official_store_name") or "").lower()
        if is_official_store and (
            not brand_low
            or brand_low in official_name
            or (brand_low == "jordan" and "nike" in official_name)
            or "falabella" in official_name
            or "sportline" in official_name
            or "branchos" in official_name
        ):
            official_prices.append(float(price))
        market_prices.append(float(price))

    if len(official_prices) >= 2:
        med = market_median(official_prices)
        if med:
            return {"price": round(med), "comparables": len(official_prices), "source": "mercadolibre_oficial_co"}
    if len(market_prices) >= 3:
        med = market_median(market_prices)
        if med:
            return {"price": round(med), "comparables": len(market_prices), "source": "mercadolibre_mercado_co"}
    if official_prices:
        return {"price": round(official_prices[0]), "comparables": len(official_prices), "source": "mercadolibre_oficial_co"}
    return {"price": None, "comparables": len(market_prices), "source": None}


def _cache_get(db_path: Optional[str], key: str) -> Optional[dict]:
    if not db_path:
        return None
    try:
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS market_cache (key TEXT PRIMARY KEY, payload TEXT, ts REAL)"
        )
        row = conn.execute("SELECT payload, ts FROM market_cache WHERE key=?", (key,)).fetchone()
        conn.close()
        if row and (time.time() - row[1]) < CACHE_TTL_SEC:
            return json.loads(row[0])
    except Exception:
        return None
    return None


def _cache_put(db_path: Optional[str], key: str, data: dict) -> None:
    if not db_path:
        return
    try:
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS market_cache (key TEXT PRIMARY KEY, payload TEXT, ts REAL)"
        )
        conn.execute(
            "INSERT OR REPLACE INTO market_cache VALUES (?, ?, ?)",
            (key, json.dumps(data), time.time()),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def lookup_colombia_price(
    brand: str,
    model_or_title: str,
    sku: Optional[str] = None,
    category: str = "tenis",
    cat: Optional[dict] = None,
    db_path: Optional[str] = None,
    discount_vs_official: float = 0.20,
    live: bool = True,
    fetcher: Optional[Callable[[str], dict]] = None,
) -> dict:
    """Devuelve el precio oficial estimado/real en Colombia y el precio competitivo sugerido."""
    cat = cat or catalog.load()
    q = clean_query(brand, model_or_title, sku)
    cache_key = f"{brand.lower()}|{category}|{q.lower()}"

    cached = _cache_get(db_path, cache_key)
    if cached:
        official = cached["official_price_cop"]
        return {
            **cached,
            "suggested_sale_cop": round(official * (1.0 - discount_vs_official)),
            "discount_vs_official": discount_vs_official,
            "cached": True,
        }

    official_price: Optional[float] = None
    comparables = 0
    source = "sin_referencia"

    # Nivel 1: Consulta sana en vivo a MercadoLibre Colombia (si está habilitado)
    if live and q:
        fetch_fn = fetcher or _default_mco_fetch
        try:
            payload = fetch_fn(q)
            extracted = _extract_mco_prices(payload, brand)
            if extracted["price"]:
                official_price = float(extracted["price"])
                comparables = int(extracted["comparables"])
                source = str(extracted["source"])
        except Exception:
            pass

    # Nivel 2: Tabla de modelos oficiales en fixtures/catalogo_co.json
    if official_price is None:
        model_match = catalog.detect_official_model_price(cat, brand, model_or_title)
        if model_match:
            official_price = float(model_match[1])
            comparables = max(3, int(cat.get("n_por_defecto", 3)))
            source = f"catalogo_modelo:{model_match[0]}"

    # Nivel 3: Referencia base por marca y categoría
    if official_price is None:
        ref = catalog.reference(cat, brand, category, model_or_title)
        if ref:
            official_price = float(ref[0])
            comparables = int(ref[1])
            source = f"catalogo_categoria:{brand}:{category}"

    if official_price is None:
        return {
            "official_price_cop": None,
            "suggested_sale_cop": None,
            "discount_vs_official": discount_vs_official,
            "comparables": 0,
            "source": "sin_referencia",
            "query": q,
            "cached": False,
        }

    result = {
        "official_price_cop": round(official_price),
        "suggested_sale_cop": round(official_price * (1.0 - discount_vs_official)),
        "discount_vs_official": discount_vs_official,
        "comparables": comparables,
        "source": source,
        "query": q,
        "cached": False,
    }
    _cache_put(
        db_path,
        cache_key,
        {
            "official_price_cop": result["official_price_cop"],
            "comparables": comparables,
            "source": source,
            "query": q,
        },
    )
    return result
