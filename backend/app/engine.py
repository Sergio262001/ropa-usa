"""Motor de costo puesto (landed cost), escenarios y semáforo.

Todos los parámetros son PROVISIONALES. Arancel, IVA y el tratamiento de
envíos < USD 200 deben ser validados por un agente aduanero o contador.
La versión Swift (ios/RopaCore) debe dar los mismos resultados: ambas se
verifican contra fixtures/casos.json.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import List, Optional, Sequence

CUSTOMS_TAXED = "impuestos"   # cobra arancel + IVA (por defecto, conservador)
CUSTOMS_EXEMPT = "exento"     # solo si un agente aduanero lo confirmó


@dataclass
class Config:
    # Compra y logística
    sales_tax_rate: float = 0.07        # Florida 7 %; Delaware 0 %
    shipping_per_lb_usd: float = 6.0    # tarifa real del casillero (pendiente)
    volumetric_divisor: float = 166.0   # pulgadas³ por libra (courier EE. UU.)
    insurance_rate: float = 0.02
    fx_buffer: float = 0.015            # cobertura cambiaria sobre la TRM
    # Aduana (provisional)
    customs_mode: str = CUSTOMS_TAXED
    duty_rate: float = 0.15
    vat_rate: float = 0.19
    # Venta en Colombia (% sobre precio de venta)
    platform_fee_rate: float = 0.12
    gateway_rate: float = 0.035
    withholding_rate: float = 0.015
    return_reserve_rate: float = 0.03
    national_shipping_cop: float = 12000.0
    # Escenarios
    conservative_factor: float = 0.90
    optimistic_factor: float = 1.10
    conservative_extra_reserve: float = 0.03
    # Semáforo (margen = ganancia / costo puesto)
    green_min: float = 0.20
    yellow_min: float = 0.15
    min_comparables: int = 3
    # Paquete
    package_limit_usd: float = 200.0
    package_warn_ratio: float = 0.80


@dataclass
class Item:
    price_usd: float
    weight_lb: float
    trm: float                    # COP por USD (TRM del día, sin colchón)
    sale_price_cop: float         # mediana del mercado colombiano
    comparables: int = 0          # cuántos precios sustentan esa mediana
    dims_in: Optional[Sequence[float]] = None  # largo, ancho, alto en pulgadas
    us_shipping_usd: float = 0.0  # envío tienda online → casillero (0 en tienda física)


@dataclass
class Scenario:
    name: str
    sale_price_cop: float
    net_revenue_cop: float
    profit_cop: float
    margin: float


@dataclass
class Evaluation:
    landed_cost_cop: float
    landed_cost_usd: float
    trm_used: float
    billable_lb: float
    breakdown_usd: dict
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


def landed_cost_usd(item: Item, cfg: Config) -> dict:
    tax = item.price_usd * cfg.sales_tax_rate
    shipping = billable_weight_lb(item, cfg) * cfg.shipping_per_lb_usd
    insurance = item.price_usd * cfg.insurance_rate
    cif = item.price_usd + item.us_shipping_usd + shipping + insurance
    if cfg.customs_mode == CUSTOMS_EXEMPT:
        duty = vat = 0.0
    else:
        duty = cif * cfg.duty_rate
        vat = (cif + duty) * cfg.vat_rate
    total = item.price_usd + tax + item.us_shipping_usd + shipping + insurance + duty + vat
    return {"precio": item.price_usd, "sales_tax": tax, "envio_eeuu": item.us_shipping_usd, "transporte": shipping,
            "seguro": insurance, "arancel": duty, "iva": vat, "total": total}


def _scenario(name: str, sale: float, cost_cop: float, cfg: Config, extra: float = 0.0) -> Scenario:
    fees = (cfg.platform_fee_rate + cfg.gateway_rate + cfg.withholding_rate
            + cfg.return_reserve_rate + extra)
    net = sale * (1 - fees) - cfg.national_shipping_cop
    profit = net - cost_cop
    margin = profit / cost_cop if cost_cop > 0 else 0.0
    return Scenario(name, round(sale), round(net), round(profit), round(margin, 4))


def evaluate(item: Item, cfg: Optional[Config] = None) -> Evaluation:
    cfg = cfg or Config()
    if item.price_usd <= 0 or item.trm <= 0 or item.weight_lb <= 0:
        raise ValueError("precio, peso y TRM deben ser positivos")
    b = landed_cost_usd(item, cfg)
    trm = item.trm * (1 + cfg.fx_buffer)
    cost_cop = b["total"] * trm
    sale = item.sale_price_cop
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

    reasons = [f"Ganas unos ${base.profit_cop:,.0f} COP ({base.margin:.0%} sobre lo que te cuesta)."]
    if verdict == "COMPRAR" and cons.profit_cop < 0:
        verdict, color = "PENSARLO", "amarillo"
        reasons.append("Si se vende más barato, pierdes dinero.")
    if item.comparables < cfg.min_comparables:
        if verdict == "COMPRAR":
            verdict, color = "PENSARLO", "amarillo"
        reasons.append(f"Solo hay {item.comparables} precio(s) en Colombia para comparar.")
    return Evaluation(round(cost_cop), round(b["total"], 2), round(trm, 2),
                      round(billable_weight_lb(item, cfg), 2),
                      {k: round(v, 2) for k, v in b.items()}, scenarios,
                      verdict, color, " ".join(reasons))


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
    return {"total_usd": round(total, 2), "restante_usd": round(cfg.package_limit_usd - total, 2),
            "nivel": level, "mensaje": msg}
