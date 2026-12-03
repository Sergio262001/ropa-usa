"""Negocio 2 (Bot Discord Tenis): evalúa descuentos en tiendas oficiales hacia Anna, TX → Colombia."""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from app import catalog, colombia_market
from app.engine import Config, Evaluation, Item, evaluate, price_band
from radar import official_scrapers, sizes
from radar.google_shopping import STORES

_RADAR_CFG_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "radar_config.json")

MIN_DISCOUNT = 0.20
BRANDS = {"Nike", "Jordan", "Adidas"}


def load_radar_config(path: str = _RADAR_CFG_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def config_from_radar(radar_cfg: Optional[dict] = None) -> Config:
    """Construye un Config del motor financiero a partir de fixtures/radar_config.json."""
    rc = radar_cfg or load_radar_config()
    bodega = rc.get("bodega", {})
    venta = rc.get("venta_colombia", {})
    log = rc.get("logistica", {})
    filtros = rc.get("filtros", {})
    return Config(
        sales_tax_rate=float(bodega.get("sales_tax_rate", 0.0825)),
        shipping_per_lb_usd=float(log.get("shipping_per_lb_usd", 6.0)),
        volumetric_divisor=float(log.get("volumetric_divisor", 166.0)),
        insurance_rate=float(log.get("insurance_rate", 0.02)),
        fx_buffer=float(log.get("fx_buffer", 0.015)),
        customs_mode=str(log.get("customs_mode", "impuestos")),
        duty_rate=float(log.get("duty_rate", 0.15)),
        vat_rate=float(log.get("vat_rate", 0.19)),
        packaging_cost_cop=float(venta.get("packaging_cost_cop", 5000.0)),
        seller_commission_pct=float(venta.get("seller_commission_pct", 0.10)),
        seller_commission_fixed_cop=float(venta.get("seller_commission_fixed_cop", 0.0)),
        national_shipping_cop=float(venta.get("national_shipping_cop", 12000.0)),
        use_marketplace_fees=bool(venta.get("use_marketplace_fees", False)),
        default_discount_vs_official=float(venta.get("default_discount_under_official_co", 0.20)),
        min_profit_cop=float(filtros.get("min_profit_cop", 120000.0)),
        package_limit_usd=float(log.get("package_limit_usd", 200.0)),
    )


@dataclass
class Deal:
    offer: object
    brand: str
    category: str
    sku: Optional[str]
    discount: float                       # descuento en EE. UU. frente al precio original
    official_price_co_cop: float          # precio en tienda oficial de Colombia
    our_sale_price_cop: float             # nuestro precio competitivo por debajo de tienda oficial
    discount_vs_official_co: float        # % por debajo de la tienda oficial en Colombia
    market_source: str                    # fuente del precio en Colombia
    us_shipping_usd: float                # envío dentro de EE. UU. hasta Anna, TX
    ev: Evaluation
    band: Dict[str, Optional[float]]
    max_units: int                        # cuántos pares caben en el paquete de US$200
    is_100_rentable: bool                 # cumple ganancia libre >= min_profit_cop, semáforo y talla
    signals: List[str] = field(default_factory=list)
    gender: str = "unisex"
    matching_sizes: List[str] = field(default_factory=list)
    size_check_reason: Optional[str] = None


def us_shipping(offer) -> float:
    t = STORES["tiendas"].get(offer.official or "")
    if not t:
        return 8.0
    return 0.0 if offer.price_usd >= t["gratis_desde_usd"] else t["envio_usd"]


def online_config(base: Optional[Config] = None) -> Config:
    if base is not None:
        return base
    return config_from_radar()


def assess(
    offer,
    cat: dict,
    trm: float,
    avg_30d: Optional[float] = None,
    cfg: Optional[Config] = None,
    min_discount: Optional[float] = None,
    low_30d: Optional[float] = None,
    radar_cfg: Optional[dict] = None,
    db_path: Optional[str] = None,
    live_market: bool = False,
    market_fetcher: Optional[Callable[[str], dict]] = None,
    check_live_stock: bool = False,
    stock_fetcher: Optional[Callable[[object], Tuple[Optional[str], List[str]]]] = None,
) -> Optional[Deal]:
    rc = radar_cfg or load_radar_config()
    cfg = cfg or config_from_radar(rc)
    filtros = rc.get("filtros", {})
    allowed_brands = set(rc.get("marcas", list(BRANDS)))
    allowed_categories = set(rc.get("categorias", ["tenis"]))
    eff_min_discount = float(
        min_discount if min_discount is not None else filtros.get("min_discount_pct", MIN_DISCOUNT)
    )
    solo_adultos = bool(filtros.get("solo_adultos", True))
    excluir_sandalias = bool(filtros.get("excluir_sandalias", True))
    exigir_talla = bool(filtros.get("exigir_talla_en_stock", True))
    men_targets = list(filtros.get("tallas_hombre_us", sizes.DEFAULT_MEN_SIZES_US))
    women_targets = list(filtros.get("tallas_mujer_us", sizes.DEFAULT_WOMEN_SIZES_US))

    brand = catalog.detect_brand(offer.title, cat)
    category = getattr(offer, "category", None) or catalog.detect_category(offer.title)
    if brand not in allowed_brands or category not in allowed_categories:
        return None

    offer_gender = getattr(offer, "gender", None)
    if solo_adultos and sizes.is_kids_product(offer.title, gender=offer_gender):
        return None
    if excluir_sandalias and sizes.is_sandal_or_slide(offer.title):
        return None

    ref = offer.old_price_usd or avg_30d
    if not ref or ref <= offer.price_usd:
        return None
    discount = 1.0 - (offer.price_usd / ref)
    if discount < eff_min_discount:
        return None

    cat_spec = cat.get("categorias", {}).get(category)
    if not cat_spec:
        return None

    market = colombia_market.lookup_colombia_price(
        brand=brand,
        model_or_title=offer.title,
        sku=getattr(offer, "sku", None),
        category=category,
        cat=cat,
        db_path=db_path,
        discount_vs_official=cfg.default_discount_vs_official,
        live=live_market,
        fetcher=market_fetcher,
    )
    official_co = market.get("official_price_cop")
    if not official_co:
        return None

    ship = us_shipping(offer)
    item = Item(
        price_usd=offer.price_usd,
        weight_lb=cat_spec["peso_lb"],
        trm=trm,
        sale_price_cop=0.0,
        comparables=int(market.get("comparables", 3)),
        dims_in=cat_spec.get("caja_in"),
        us_shipping_usd=ship,
        official_price_cop=float(official_co),
        discount_vs_official=cfg.default_discount_vs_official,
    )
    ev = evaluate(item, cfg)
    band = price_band(item, cfg)
    base_profit = ev.scenarios[1].profit_cop
    cons_profit = ev.scenarios[0].profit_cop
    is_financially_rentable = (
        ev.verdict == "COMPRAR"
        and base_profit >= cfg.min_profit_cop
        and cons_profit > 0
    )

    gender = sizes.detect_gender(offer.title, fallback=offer_gender)
    avail = getattr(offer, "available_sizes_us", None)
    matching_sizes: List[str] = []
    size_check_reason: Optional[str] = None

    if exigir_talla:
        if avail is None and is_financially_rentable:
            live_res = None
            if stock_fetcher is not None:
                live_res = stock_fetcher(offer)
            elif check_live_stock and getattr(offer, "link", None):
                off_key = getattr(offer, "official", None)
                if off_key == "nike" and getattr(offer, "sku", None):
                    live_res = official_scrapers.fetch_nike_live_stock(offer)
                elif off_key == "6pm":
                    live_res = official_scrapers.fetch_6pm_live_stock(offer)
            if live_res is not None:
                pdp_gender, avail = live_res
                if pdp_gender == "kids" and solo_adultos:
                    return None
                if pdp_gender:
                    gender = sizes.detect_gender(offer.title, fallback=pdp_gender)
        matching_sizes = sizes.match_target_sizes(avail, gender, men_targets, women_targets)
        if is_financially_rentable and not matching_sizes:
            size_check_reason = (
                f"Sin stock en tallas objetivo "
                f"(Hombre US {'/'.join(men_targets)} · Mujer US {'/'.join(women_targets)})"
            )
    else:
        matching_sizes = sizes.match_target_sizes(avail, gender, men_targets, women_targets)

    is_rentable = bool(is_financially_rentable and (not exigir_talla or matching_sizes))

    signals: List[str] = []
    if offer.old_price_usd and offer.is_official:
        signals.append(f"Precio original oficial US${offer.old_price_usd:.0f}")
    if avg_30d and offer.price_usd <= avg_30d * 0.85:
        signals.append(f"{1 - offer.price_usd / avg_30d:.0%} bajo su promedio de 30 días")
    if low_30d is not None:
        signals.append(
            "Precio más bajo en 30 días"
            if offer.price_usd < low_30d
            else "Ya estuvo a este precio este mes"
            if offer.price_usd <= low_30d * 1.01
            else f"Este mes estuvo más barato (US${low_30d:.0f})"
        )

    anna_tx_unit = offer.price_usd * (1 + cfg.sales_tax_rate)
    return Deal(
        offer=offer,
        brand=brand,
        category=category,
        sku=getattr(offer, "sku", None),
        discount=discount,
        official_price_co_cop=float(official_co),
        our_sale_price_cop=float(ev.scenarios[1].sale_price_cop),
        discount_vs_official_co=float(ev.discount_vs_official or cfg.default_discount_vs_official),
        market_source=str(market.get("source", "catalogo")),
        us_shipping_usd=ship,
        ev=ev,
        band=band,
        max_units=max(1, math.floor(cfg.package_limit_usd / anna_tx_unit)),
        is_100_rentable=is_rentable,
        signals=signals,
        gender=gender,
        matching_sizes=matching_sizes,
        size_check_reason=size_check_reason,
    )
