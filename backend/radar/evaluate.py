"""Negocio 2: convierte una oferta online en decisión (descuento real, margen, cómo comprar)."""
import math
from dataclasses import dataclass, field
from typing import List, Optional

from app import catalog
from app.engine import Config, Evaluation, Item, evaluate
from radar.google_shopping import STORES

MIN_DISCOUNT = 0.40
BRANDS = {"Nike", "Jordan", "Adidas"}


@dataclass
class Deal:
    offer: object
    brand: str
    category: str
    discount: float              # frente al precio original de la marca (o promedio de 30 días)
    ref_price_cop: float
    us_shipping_usd: float
    ev: Evaluation
    max_units: int               # cuántas caben en un paquete de US$200
    signals: List[str] = field(default_factory=list)   # por qué es (o no) un descuento real


def us_shipping(offer) -> float:
    t = STORES["tiendas"].get(offer.official or "")
    if not t:
        return 8.0                # otra tienda: supuesto conservador
    return 0.0 if offer.price_usd >= t["gratis_desde_usd"] else t["envio_usd"]


def online_config(base: Optional[Config] = None) -> Config:
    cfg = base or Config()
    cfg.sales_tax_rate = STORES["sales_tax_casillero"]   # el impuesto lo fija la dirección del casillero
    return cfg


def assess(offer, cat: dict, trm: float, avg_30d: Optional[float] = None, cfg: Optional[Config] = None,
           min_discount: float = MIN_DISCOUNT, low_30d: Optional[float] = None) -> Optional[Deal]:
    brand = catalog.detect_brand(offer.title, cat)
    category = catalog.detect_category(offer.title)
    if brand not in BRANDS or not category:
        return None
    ref = offer.old_price_usd or avg_30d
    if not ref or ref <= offer.price_usd:
        return None
    discount = 1 - offer.price_usd / ref
    if discount < min_discount:
        return None
    found = catalog.reference(cat, brand, category)
    if not found:
        return None
    sale, n, weight, box = found
    ship = us_shipping(offer)
    cfg = online_config(cfg)
    ev = evaluate(Item(offer.price_usd, weight, trm, sale, n, box, ship), cfg)

    signals = []
    if offer.old_price_usd and offer.is_official:
        signals.append(f"Precio original de la marca US${offer.old_price_usd:.0f}")
    if avg_30d and offer.price_usd <= avg_30d * 0.85:
        signals.append(f"{1 - offer.price_usd / avg_30d:.0%} bajo su promedio de 30 días")
    if low_30d is not None:
        signals.append("Precio más bajo en 30 días" if offer.price_usd < low_30d
                       else "Ya estuvo a este precio este mes" if offer.price_usd <= low_30d * 1.01
                       else f"Este mes estuvo más barato (US${low_30d:.0f})")
    landed_unit = offer.price_usd * (1 + cfg.sales_tax_rate)
    return Deal(offer, brand, category, discount, sale, ship, ev,
                max(1, math.floor(cfg.package_limit_usd / landed_unit)), signals)
