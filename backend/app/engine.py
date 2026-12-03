"""Motor de costo puesto (landed cost), banda competitiva, escenarios y semáforo.

Todos los parámetros son PROVISIONALES. Arancel, IVA y el tratamiento de
envíos < USD 200 deben ser validados por un agente aduanero o contador.
La versión Swift (ios/RopaCore) debe dar los mismos resultados: ambas se
verifican contra fixtures/casos.json.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Dict, List, Optional, Sequence

CUSTOMS_TAXED = "impuestos"   # cobra arancel + IVA (por defecto, conservador)
CUSTOMS_EXEMPT = "exento"     # solo si un agente aduanero lo confirmó


@dataclass
class Config:
    # Compra y logística EE. UU. -> Bodega Anna, TX (75409)
    sales_tax_rate: float = 0.0825      # Texas 8.25 % (Anna, TX)
    shipping_per_lb_usd: float = 6.0    # tarifa real Anna, TX -> Colombia (pendiente confirmar)
    volumetric_divisor: float = 166.0   # pulgadas³ por libra (courier EE. UU.)
    insurance_rate: float = 0.02
    fx_buffer: float = 0.015            # cobertura cambiaria sobre la TRM
    # Aduana (provisional)
    customs_mode: str = CUSTOMS_TAXED
    duty_rate: float = 0.15
    vat_rate: float = 0.19
    # Etapa 1: Venta directa en Colombia (embalaje + comisión de vendedor + envío nacional)
    packaging_cost_cop: float = 5000.0
    seller_commission_pct: float = 0.10       # % directo sobre el precio de venta final
    seller_commission_fixed_cop: float = 0.0  # si > 0, usa monto fijo en COP por prenda
    national_shipping_cop: float = 12000.0
    # Etapa futura: Gastos operativos de Marketplace (apagados en Etapa 1)
    use_marketplace_fees: bool = False
    platform_fee_rate: float = 0.12
    gateway_rate: float = 0.035
    withholding_rate: float = 0.015
    return_reserve_rate: float = 0.03
    # Estrategia competitiva frente a tienda oficial en Colombia y rentabilidad
    default_discount_vs_official: float = 0.20  # vender 20 % por debajo de tienda oficial CO
    min_profit_cop: float = 120000.0            # ganancia libre mínima en COP (criterio tenis)
    # Escenarios
    conservative_factor: float = 0.90
    optimistic_factor: float = 1.10
    conservative_extra_reserve: float = 0.03
    # Semáforo (margen = ganancia / costo puesto)
    green_min: float = 0.20
    yellow_min: float = 0.15
    min_comparables: int = 3
    # Paquete (Anna, TX -> Colombia)
    package_limit_usd: float = 200.0
    package_warn_ratio: float = 0.80


@dataclass
class Item:
    price_usd: float
    weight_lb: float
    trm: float                              # COP por USD (TRM del día, sin colchón)
    sale_price_cop: float = 0.0             # precio nuestro de venta en COP (o 0 si se deriva de oficial)
    comparables: int = 0                    # cuántos precios sustentan la referencia
    dims_in: Optional[Sequence[float]] = None  # largo, ancho, alto en pulgadas
    us_shipping_usd: float = 0.0            # envío tienda online -> Anna, TX (0 en tienda física)
    official_price_cop: Optional[float] = None     # precio en tienda oficial de Colombia
    discount_vs_official: Optional[float] = None   # descuento competitivo aplicado vs tienda oficial


@dataclass
class Scenario:
    name: str
    sale_price_cop: float
    seller_commission_cop: float
    net_revenue_cop: float
    profit_cop: float
    margin: float


@dataclass
class Evaluation:
    landed_cost_cop: float
    landed_cost_usd: float
    anna_tx_cost_usd: float
    anna_tx_cost_cop: float
    colombia_import_usd: float
    packaging_cost_cop: float
    trm_used: float
    billable_lb: float
    breakdown_usd: Dict[str, float]
    official_price_cop: Optional[float]
    discount_vs_official: Optional[float]
    scenarios: List[Scenario]
    verdict: str                  # COMPRAR | PENSARLO | NO COMPRAR
    color: str                    # verde | amarillo | rojo
    explanation: str


def billable_weight_lb(item: Item, cfg: Config) -> float:
    """max(peso real, peso volumétrico)."""
    if item.dims_in and len(item.dims_in) == 3:
        l, w, h = item.dims_in
        return max(item.weight_lb, (l * w * h) / cfg.volumetric_divisor)
    return item.weight_lb


def landed_cost_usd(item: Item, cfg: Config) -> Dict[str, float]:
    """Desglose separado en Tramo 1 (Anna, TX) y Tramo 2 (Importación a Colombia)."""
    tax = item.price_usd * cfg.sales_tax_rate
    total_anna_tx = item.price_usd + tax + item.us_shipping_usd

    shipping = billable_weight_lb(item, cfg) * cfg.shipping_per_lb_usd
    insurance = item.price_usd * cfg.insurance_rate
    cif = item.price_usd + item.us_shipping_usd + shipping + insurance
    if cfg.customs_mode == CUSTOMS_EXEMPT:
        duty = vat = 0.0
    else:
        duty = cif * cfg.duty_rate
        vat = (cif + duty) * cfg.vat_rate
    colombia_import = shipping + insurance + duty + vat
    total = total_anna_tx + colombia_import
    return {
        "precio": item.price_usd,
        "sales_tax": tax,
        "envio_eeuu": item.us_shipping_usd,
        "total_anna_tx": total_anna_tx,
        "transporte": shipping,
        "seguro": insurance,
        "arancel": duty,
        "iva": vat,
        "colombia_import": colombia_import,
        "total": total,
    }


def _resolve_sale_and_discount(item: Item, cfg: Config) -> tuple[float, Optional[float]]:
    if item.sale_price_cop and item.sale_price_cop > 0:
        disc = None
        if item.official_price_cop and item.official_price_cop > 0:
            disc = round(1.0 - (item.sale_price_cop / item.official_price_cop), 4)
        return float(item.sale_price_cop), disc
    if item.official_price_cop and item.official_price_cop > 0:
        disc = cfg.default_discount_vs_official if item.discount_vs_official is None else item.discount_vs_official
        disc = max(0.0, min(0.95, float(disc)))
        return float(round(item.official_price_cop * (1.0 - disc))), round(disc, 4)
    raise ValueError("sale_price_cop u official_price_cop deben ser positivos")


def _seller_commission(sale: float, cfg: Config) -> float:
    if cfg.seller_commission_fixed_cop > 0:
        return float(cfg.seller_commission_fixed_cop)
    return sale * cfg.seller_commission_pct


def _marketplace_fee_rate(cfg: Config) -> float:
    if not cfg.use_marketplace_fees:
        return 0.0
    return cfg.platform_fee_rate + cfg.gateway_rate + cfg.withholding_rate + cfg.return_reserve_rate


def _scenario(name: str, sale: float, cost_cop: float, cfg: Config, extra: float = 0.0) -> Scenario:
    seller_comm = _seller_commission(sale, cfg)
    mkt_rate = _marketplace_fee_rate(cfg) + extra
    net = sale - seller_comm - (sale * mkt_rate) - cfg.national_shipping_cop
    profit = net - cost_cop
    margin = profit / cost_cop if cost_cop > 0 else 0.0
    return Scenario(
        name=name,
        sale_price_cop=round(sale),
        seller_commission_cop=round(seller_comm),
        net_revenue_cop=round(net),
        profit_cop=round(profit),
        margin=round(margin, 4),
    )


def evaluate(item: Item, cfg: Optional[Config] = None) -> Evaluation:
    cfg = cfg or Config()
    if item.price_usd <= 0 or item.trm <= 0 or item.weight_lb <= 0:
        raise ValueError("precio, peso y TRM deben ser positivos")
    sale, disc = _resolve_sale_and_discount(item, cfg)
    b = landed_cost_usd(item, cfg)
    trm = item.trm * (1 + cfg.fx_buffer)
    cost_cop = (b["total"] * trm) + cfg.packaging_cost_cop
    anna_tx_cop = b["total_anna_tx"] * trm

    scenarios = [
        _scenario("conservador", sale * cfg.conservative_factor, cost_cop, cfg, cfg.conservative_extra_reserve),
        _scenario("base", sale, cost_cop, cfg),
        _scenario("optimista", sale * cfg.optimistic_factor, cost_cop, cfg),
    ]
    cons, base = scenarios[0], scenarios[1]

    if base.margin >= cfg.green_min:
        verdict, color = "COMPRAR", "verde"
    elif base.margin >= cfg.yellow_min:
        verdict, color = "PENSARLO", "amarillo"
    else:
        verdict, color = "NO COMPRAR", "rojo"

    reasons = [
        f"Ganas unos ${base.profit_cop:,.0f} COP ({base.margin:.0%} sobre lo que te cuesta; vendedor ${base.seller_commission_cop:,.0f} COP)."
    ]
    if verdict == "COMPRAR" and cons.profit_cop < 0:
        verdict, color = "PENSARLO", "amarillo"
        reasons.append("Si se vende más barato, pierdes dinero.")
    if item.comparables < cfg.min_comparables:
        if verdict == "COMPRAR":
            verdict, color = "PENSARLO", "amarillo"
        reasons.append(f"Solo hay {item.comparables} precio(s) en Colombia para comparar.")
    return Evaluation(
        landed_cost_cop=round(cost_cop),
        landed_cost_usd=round(b["total"], 2),
        anna_tx_cost_usd=round(b["total_anna_tx"], 2),
        anna_tx_cost_cop=round(anna_tx_cop),
        colombia_import_usd=round(b["colombia_import"], 2),
        packaging_cost_cop=round(cfg.packaging_cost_cop),
        trm_used=round(trm, 2),
        billable_lb=round(billable_weight_lb(item, cfg), 2),
        breakdown_usd={k: round(v, 2) for k, v in b.items()},
        official_price_cop=round(item.official_price_cop) if item.official_price_cop else None,
        discount_vs_official=disc,
        scenarios=scenarios,
        verdict=verdict,
        color=color,
        explanation=" ".join(reasons),
    )


def price_band(item: Item, cfg: Optional[Config] = None, min_profit_cop: Optional[float] = None) -> Dict[str, Optional[float]]:
    """Calcula la banda competitiva [Precio Piso Rentable <-> Precio Techo Tienda Oficial CO]."""
    cfg = cfg or Config()
    if item.price_usd <= 0 or item.trm <= 0 or item.weight_lb <= 0:
        raise ValueError("precio, peso y TRM deben ser positivos")
    b = landed_cost_usd(item, cfg)
    trm = item.trm * (1 + cfg.fx_buffer)
    cost_cop = (b["total"] * trm) + cfg.packaging_cost_cop

    var_rate = (0.0 if cfg.seller_commission_fixed_cop > 0 else cfg.seller_commission_pct) + _marketplace_fee_rate(cfg)
    denom = max(0.05, 1.0 - var_rate)
    fixed_seller = cfg.seller_commission_fixed_cop if cfg.seller_commission_fixed_cop > 0 else 0.0
    base_fixed = cost_cop + cfg.national_shipping_cop + fixed_seller

    break_even = round(base_fixed / denom)
    target_margin_profit = min_profit_cop if min_profit_cop is not None else (cost_cop * cfg.green_min)
    min_viable = round((base_fixed + target_margin_profit) / denom)
    min_profit_target_price = round((base_fixed + cfg.min_profit_cop) / denom)

    official = round(item.official_price_cop) if item.official_price_cop and item.official_price_cop > 0 else None
    suggested, disc = _resolve_sale_and_discount(item, cfg) if (item.sale_price_cop > 0 or official) else (min_viable, None)

    max_discount = None
    if official and official > min_viable:
        max_discount = round(1.0 - (min_viable / official), 4)
    elif official:
        max_discount = 0.0

    return {
        "landed_cost_cop": round(cost_cop),
        "break_even_price_cop": break_even,
        "min_viable_price_cop": min_viable,
        "min_profit_target_price_cop": min_profit_target_price,
        "suggested_sale_price_cop": round(suggested),
        "official_store_price_cop": official,
        "suggested_discount_vs_official": disc,
        "max_discount_viable": max_discount,
    }


def market_median(prices: Sequence[float], low: float = 0.5, high: float = 2.0) -> Optional[float]:
    """Mediana descartando ofertas sospechosas (fuera de [low, high] x mediana inicial)."""
    clean = [p for p in prices if p > 0]
    if not clean:
        return None
    m = median(clean)
    kept = [p for p in clean if low * m <= p <= high * m]
    return median(kept) if kept else None


def package_status(item_prices_usd: Sequence[float], cfg: Optional[Config] = None) -> dict:
    cfg = cfg or Config()
    total = sum(item_prices_usd)
    if total >= cfg.package_limit_usd:
        level, msg = "excedido", "Supera USD 200. No asumir exención: validar con agente aduanero."
    elif total >= cfg.package_limit_usd * cfg.package_warn_ratio:
        level, msg = "cerca", "Cerca de USD 200. Validar tratamiento fiscal antes de añadir más."
    else:
        level, msg = "ok", "Por debajo del umbral de aviso."
    return {
        "total_usd": round(total, 2),
        "restante_usd": round(cfg.package_limit_usd - total, 2),
        "nivel": level,
        "mensaje": msg,
    }
