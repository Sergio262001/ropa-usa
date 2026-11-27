from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .engine import Config, Item, evaluate, market_median, package_status

app = FastAPI(title="Ropa USA - API", version="0.2.0")


class EvaluateIn(BaseModel):
    price_usd: float = Field(gt=0)
    weight_lb: float = Field(gt=0)
    trm: float = Field(gt=0)
    dims_in: Optional[List[float]] = None
    # O se da la mediana ya calculada con cuántos precios la respaldan,
    # o se envían los precios locales y se calcula aquí.
    sale_price_cop: Optional[float] = Field(default=None, gt=0)
    comparables: Optional[int] = Field(default=None, ge=0)
    local_prices_cop: List[float] = []


class PackageIn(BaseModel):
    item_prices_usd: List[float]


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/evaluate")
def evaluate_endpoint(body: EvaluateIn):
    if body.sale_price_cop:
        sale = body.sale_price_cop
        comparables = body.comparables if body.comparables is not None else len(body.local_prices_cop)
    else:
        sale = market_median(body.local_prices_cop)
        comparables = len(body.local_prices_cop)
    if not sale:
        raise HTTPException(422, "Sin precio de mercado: envía sale_price_cop o local_prices_cop.")
    item = Item(body.price_usd, body.weight_lb, body.trm, sale, comparables, body.dims_in)
    return evaluate(item, Config())


@app.post("/package")
def package_endpoint(body: PackageIn):
    return package_status(body.item_prices_usd)
