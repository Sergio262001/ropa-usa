"""Ofertas desde Google Shopping vía SerpApi (API de pago, sin raspar sitios de marcas).

Google Shopping indexa los productos que publican nike.com y adidas.com; el radar
se queda con esos (tienda oficial) y descarta revendedores.
Requiere SERPAPI_KEY. Docs: https://serpapi.com/google-shopping-api
"""
import json
import os
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import List, Optional

ENDPOINT = "https://serpapi.com/search.json"
_STORES = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "tiendas_online.json")

DEFAULT_QUERIES = [
    "Nike sale shoes", "Nike sale clothing", "Jordan sale",
    "Adidas sale shoes", "Adidas sale clothing", "Adidas outlet",
]


def load_stores(path: str = _STORES) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


STORES = load_stores()


def official_store(source: str) -> Optional[str]:
    """Clave de la tienda oficial ('nike', 'adidas') o None si es otra tienda."""
    s = source.strip().lower()
    for key, t in STORES["tiendas"].items():
        if s in t["alias"]:
            return key
    return None


@dataclass
class Offer:
    key: str
    title: str
    price_usd: float
    old_price_usd: Optional[float]
    store: str
    link: str
    thumbnail: Optional[str]
    official: Optional[str] = None   # 'nike' / 'adidas' si lo vende la marca

    @property
    def is_official(self) -> bool:
        return self.official is not None


def fetch(query: str, api_key: str, timeout: int = 30) -> dict:
    params = urllib.parse.urlencode({"engine": "google_shopping", "q": query, "gl": "us", "hl": "en",
                                     "api_key": api_key})
    with urllib.request.urlopen(f"{ENDPOINT}?{params}", timeout=timeout) as r:
        return json.load(r)


def parse(payload: dict) -> List[Offer]:
    out = []
    for r in payload.get("shopping_results", []):
        price = r.get("extracted_price")
        if not isinstance(price, (int, float)) or price <= 0 or not r.get("title"):
            continue
        old = r.get("extracted_old_price")
        link = r.get("product_link") or r.get("link") or ""
        store = r.get("source", "")
        key = str(r.get("product_id") or link or (r["title"] + "|" + store))
        out.append(Offer(key, r["title"], float(price), float(old) if isinstance(old, (int, float)) else None,
                         store, link, r.get("thumbnail"), official_store(store)))
    return out


def api_key_from_env() -> Optional[str]:
    return os.environ.get("SERPAPI_KEY")
