"""Ofertas desde Google Shopping vía SerpApi (opcional) y modelo unificado Offer."""
import json
import os
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import List, Optional

ENDPOINT = "https://serpapi.com/search.json"
_STORES = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "tiendas_online.json")

DEFAULT_QUERIES = [
    "Nike sale shoes", "Jordan sale shoes", "Adidas sale shoes",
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
    sku: Optional[str] = None        # código de estilo (ej. CW2288-111, JH6789)
    category: Optional[str] = None   # 'tenis' cuando viene de un feed exclusivo de calzado
    gender: Optional[str] = None     # 'men' | 'women' | 'unisex' | 'kids'
    available_sizes_us: Optional[List[str]] = None

    @property
    def is_official(self) -> bool:
        return self.official is not None


def fetch(query: str, api_key: str, timeout: int = 30) -> dict:
    params = urllib.parse.urlencode({"engine": "google_shopping", "q": query, "gl": "us", "hl": "en",
                                     "api_key": api_key})
    with urllib.request.urlopen(f"{ENDPOINT}?{params}", timeout=timeout) as r:
        return json.load(r)


def parse(payload: dict) -> List[Offer]:
    """Soporta tanto respuestas de Google Shopping ('shopping_results') como fixtures del scraper ('ofertas')."""
    out: List[Offer] = []
    if "ofertas" in payload:
        for r in payload.get("ofertas", []):
            price = r.get("price_usd")
            if not isinstance(price, (int, float)) or price <= 0 or not r.get("title"):
                continue
            old = r.get("old_price_usd")
            store = r.get("store", "")
            official = r.get("official") or official_store(store)
            out.append(Offer(
                key=str(r.get("key") or r.get("sku") or r.get("link") or r["title"]),
                title=r["title"],
                price_usd=float(price),
                old_price_usd=float(old) if isinstance(old, (int, float)) else None,
                store=store,
                link=r.get("link") or "",
                thumbnail=r.get("thumbnail"),
                official=official,
                sku=r.get("sku"),
                category=r.get("category"),
                gender=r.get("gender"),
                available_sizes_us=(
                    [str(x) for x in r["available_sizes_us"]]
                    if isinstance(r.get("available_sizes_us"), list)
                    else None
                ),
            ))
        return out

    for r in payload.get("shopping_results", []):
        price = r.get("extracted_price")
        if not isinstance(price, (int, float)) or price <= 0 or not r.get("title"):
            continue
        old = r.get("extracted_old_price")
        link = r.get("product_link") or r.get("link") or ""
        store = r.get("source", "")
        key = str(r.get("product_id") or link or (r["title"] + "|" + store))
        out.append(Offer(
            key=key,
            title=r["title"],
            price_usd=float(price),
            old_price_usd=float(old) if isinstance(old, (int, float)) else None,
            store=store,
            link=link,
            thumbnail=r.get("thumbnail"),
            official=official_store(store),
            sku=r.get("sku"),
            category=r.get("category"),
        ))
    return out


def api_key_from_env() -> Optional[str]:
    return os.environ.get("SERPAPI_KEY")
