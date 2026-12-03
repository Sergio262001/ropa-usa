from __future__ import annotations

import base64
import binascii
import json
import os
import re
import sys
import uuid
from dataclasses import asdict
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

_ROOT_DIR = os.path.dirname(_BACKEND_DIR)
_ENV_PATH = os.path.join(_ROOT_DIR, ".env")

try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv(_ENV_PATH, override=False)
except Exception:
    pass

from app import catalog, colombia_market, local_ocr, ross_tag, vision_analyzer  # noqa: E402
from app.engine import (  # noqa: E402
    CUSTOMS_EXEMPT,
    CUSTOMS_TAXED,
    Config,
    Item,
    evaluate,
    market_median,
    package_status,
    price_band,
)
from app.repository import AppRepository  # noqa: E402
from radar import google_shopping as gs  # noqa: E402
from radar import notify, official_scrapers, sizes  # noqa: E402
from radar import trm as trm_api  # noqa: E402
from radar.evaluate import assess, config_from_radar, load_radar_config  # noqa: E402
from radar.store import Store  # noqa: E402

_PREVIEW_PATH = os.path.join(_ROOT_DIR, "preview", "index.html")
_DEFAULT_RADAR_CFG = os.path.join(_ROOT_DIR, "fixtures", "radar_config.json")
_DEFAULT_SNEAKER_FIXTURE = os.path.join(_ROOT_DIR, "fixtures", "ofertas_tenis_ejemplo.json")
_DEFAULT_UPLOADS_DIR = os.path.join(_BACKEND_DIR, "uploads")

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_SAFE_FILENAME_RE = re.compile(r"^(tag|garment)_[a-f0-9]{32}\.(jpg|png|webp)$")
_MAX_IMAGE_BYTES = 8 * 1024 * 1024
_MIME_TO_EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
_EXT_TO_MIME = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}

_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "ALLOWED_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if o.strip()
]

app = FastAPI(title="Ropa USA - API", version="0.5.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

_REPO_CACHE: Dict[str, AppRepository] = {}


def get_repo() -> AppRepository:
    db_path = os.environ.get("ROPA_DB_PATH") or os.path.join(_BACKEND_DIR, "app_data.db")
    if db_path not in _REPO_CACHE:
        _REPO_CACHE[db_path] = AppRepository(db_path)
    return _REPO_CACHE[db_path]


def get_uploads_dir() -> str:
    d = os.environ.get("ROPA_UPLOADS_DIR") or _DEFAULT_UPLOADS_DIR
    os.makedirs(d, exist_ok=True)
    return d


def get_radar_config_path() -> str:
    return os.environ.get("ROPA_RADAR_CONFIG_PATH") or _DEFAULT_RADAR_CFG


def _sanitize_str(value: Optional[str], max_len: int = 160) -> Optional[str]:
    if value is None:
        return None
    cleaned = _HTML_TAG_RE.sub("", value).strip()
    return cleaned[:max_len] if cleaned else None


def _sanitize_url(value: Optional[str], max_len: int = 500) -> Optional[str]:
    if not value:
        return None
    v = value.strip()
    if v.startswith("/uploads/") or v.startswith("https://") or v.startswith("http://"):
        return v[:max_len]
    return None


def _sanitize_candidates(raw: Optional[List[Dict[str, Any]]]) -> Optional[List[Dict[str, Any]]]:
    if not raw or not isinstance(raw, list):
        return None
    clean: List[Dict[str, Any]] = []
    for item in raw[:5]:
        if not isinstance(item, dict):
            continue
        entry: Dict[str, Any] = {}
        for k, limit in (("brand", 80), ("exact_model", 140), ("style_code", 40), ("category", 40), ("reason", 320)):
            val = _sanitize_str(str(item[k]), limit) if item.get(k) is not None else None
            if val:
                entry[k] = val
        if item.get("reference_url"):
            ref = _sanitize_url(str(item["reference_url"]))
            if ref:
                entry["reference_url"] = ref
        for num_k in ("official_price_co_cop", "confidence"):
            if item.get(num_k) is not None:
                try:
                    entry[num_k] = float(item[num_k])
                except (TypeError, ValueError):
                    pass
        if entry:
            clean.append(entry)
    return clean or None


def _sanitize_ocr_lines(raw: Optional[Dict[str, List[str]]]) -> Optional[Dict[str, List[str]]]:
    if not raw or not isinstance(raw, dict):
        return None
    out: Dict[str, List[str]] = {}
    for slot in ("tag", "garment"):
        lines = raw.get(slot)
        if isinstance(lines, list):
            cleaned = [c for c in (_sanitize_str(str(x), 120) for x in lines[:40]) if c]
            out[slot] = cleaned
        else:
            out[slot] = []
    return out if (out["tag"] or out["garment"]) else None


def _save_base64_image(b64_or_data_url: str, prefix: str) -> str:
    mime, raw_b64 = vision_analyzer.parse_data_url_image(b64_or_data_url)
    ext = _MIME_TO_EXT.get(mime)
    if not ext:
        raise HTTPException(422, "Formato de imagen no soportado. Usa JPEG, PNG o WebP.")
    try:
        raw_bytes = base64.b64decode(raw_b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, "Imagen base64 inválida.") from exc
    if not raw_bytes or len(raw_bytes) > _MAX_IMAGE_BYTES:
        raise HTTPException(422, "Imagen vacía o excede el límite de 8 MB.")

    filename = f"{prefix}_{uuid.uuid4().hex}.{ext}"
    out_path = os.path.join(get_uploads_dir(), filename)
    with open(out_path, "wb") as f:
        f.write(raw_bytes)
    return f"/uploads/{filename}"


class EvaluateIn(BaseModel):
    price_usd: float = Field(gt=0)
    weight_lb: float = Field(gt=0)
    trm: float = Field(gt=0)
    dims_in: Optional[List[float]] = None
    us_shipping_usd: float = Field(default=0.0, ge=0)
    sale_price_cop: Optional[float] = Field(default=None, gt=0)
    official_price_cop: Optional[float] = Field(default=None, gt=0)
    discount_vs_official: Optional[float] = Field(default=None, ge=0, lt=0.95)
    comparables: Optional[int] = Field(default=None, ge=0)
    local_prices_cop: List[float] = []
    brand: Optional[str] = None
    model_title: Optional[str] = None
    sku: Optional[str] = None
    category: str = "tenis"
    live_market: bool = False
    sales_tax_rate: Optional[float] = Field(default=None, ge=0, le=0.25)
    packaging_cost_cop: Optional[float] = Field(default=None, ge=0)
    seller_commission_pct: Optional[float] = Field(default=None, ge=0, le=0.5)
    seller_commission_fixed_cop: Optional[float] = Field(default=None, ge=0)
    national_shipping_cop: Optional[float] = Field(default=None, ge=0)
    use_marketplace_fees: bool = False
    customs_mode: str = CUSTOMS_TAXED


class PackageIn(BaseModel):
    item_prices_usd: List[float]


class ScanAnalyzeIn(BaseModel):
    tag_image_b64: Optional[str] = None
    garment_image_b64: Optional[str] = None
    ocr_lines: List[str] = []
    barcode: Optional[str] = Field(default=None, max_length=64)
    trm: float = Field(default=3950.0, gt=0)
    live_market: bool = False


class ScanCreateIn(BaseModel):
    id: Optional[str] = None
    tienda: str = Field(default="Ross", min_length=1, max_length=80)
    marca: Optional[str] = Field(default=None, max_length=80)
    categoria: str = Field(default="camiseta", min_length=1, max_length=40)
    modelo: Optional[str] = Field(default=None, max_length=140)
    talla: Optional[str] = Field(default=None, max_length=30)
    upc: Optional[str] = Field(default=None, max_length=32)
    ross_sku: Optional[str] = Field(default=None, max_length=32)
    style_code: Optional[str] = Field(default=None, max_length=32)
    is_clearance: bool = False
    precio_usd: float = Field(gt=0)
    compare_at_usd: Optional[float] = Field(default=None, gt=0)
    weight_lb: Optional[float] = Field(default=None, gt=0)
    dims_in: Optional[List[float]] = None
    trm: float = Field(default=3950.0, gt=0)
    official_price_cop: Optional[float] = Field(default=None, gt=0)
    discount_vs_official: Optional[float] = Field(default=None, ge=0, lt=0.95)
    live_market: bool = False
    foto_etiqueta_url: Optional[str] = Field(default=None, max_length=500)
    foto_prenda_url: Optional[str] = Field(default=None, max_length=500)
    google_shopping_url: Optional[str] = Field(default=None, max_length=500)
    google_images_url: Optional[str] = Field(default=None, max_length=500)
    mercadolibre_url: Optional[str] = Field(default=None, max_length=500)
    analysis_mode: Optional[str] = Field(default=None, max_length=40)
    candidates: Optional[List[Dict[str, Any]]] = None
    ocr_lines: Optional[Dict[str, List[str]]] = None


class ScanPriceUpdateIn(BaseModel):
    precio_usd: float = Field(gt=0)


class ScanReviewIn(BaseModel):
    decision: str = Field(pattern="^(COMPRAR|NO COMPRAR)$")
    official_price_cop: Optional[float] = Field(default=None, gt=0)
    discount_vs_official: Optional[float] = Field(default=None, ge=0, lt=0.95)
    approved_sale_price_cop: Optional[float] = Field(default=None, gt=0)
    nota_equipo: Optional[str] = Field(default=None, max_length=300)


class OrderCreateIn(BaseModel):
    origen: str = Field(pattern="^(tienda|online)$")
    escaneo_id: Optional[str] = Field(default=None, max_length=64)
    oferta_url: Optional[str] = Field(default=None, max_length=500)
    sku: Optional[str] = Field(default=None, max_length=40)
    tienda: str = Field(default="Ross", min_length=1, max_length=80)
    marca: str = Field(min_length=1, max_length=80)
    modelo: Optional[str] = Field(default=None, max_length=160)
    categoria: str = Field(default="tenis", max_length=40)
    talla: Optional[str] = Field(default=None, max_length=30)
    precio_usd: float = Field(gt=0)
    envio_eeuu_usd: float = Field(default=0.0, ge=0)
    precio_oficial_co_cop: Optional[float] = Field(default=None, gt=0)
    precio_venta_objetivo_cop: Optional[float] = Field(default=None, gt=0)
    trm: float = Field(default=3950.0, gt=0)


class OrderStatusIn(BaseModel):
    estado: str = Field(pattern="^(comprado|en_casillero|enviado|en_colombia|vendido|devuelto)$")
    precio_venta_cop: Optional[float] = Field(default=None, gt=0)


class RadarConfigUpdateIn(BaseModel):
    sales_tax_rate: Optional[float] = Field(default=None, ge=0, le=0.25)
    shipping_per_lb_usd: Optional[float] = Field(default=None, gt=0, le=50)
    insurance_rate: Optional[float] = Field(default=None, ge=0, le=0.25)
    duty_rate: Optional[float] = Field(default=None, ge=0, le=0.5)
    vat_rate: Optional[float] = Field(default=None, ge=0, le=0.5)
    customs_mode: Optional[str] = Field(default=None, pattern="^(impuestos|exento)$")
    packaging_cost_cop: Optional[float] = Field(default=None, ge=0)
    seller_commission_pct: Optional[float] = Field(default=None, ge=0, le=0.5)
    seller_commission_fixed_cop: Optional[float] = Field(default=None, ge=0)
    national_shipping_cop: Optional[float] = Field(default=None, ge=0)
    default_discount_under_official_co: Optional[float] = Field(default=None, ge=0, lt=0.95)
    min_discount_pct: Optional[float] = Field(default=None, ge=0, lt=0.95)
    min_profit_cop: Optional[float] = Field(default=None, ge=0)
    username: Optional[str] = Field(default=None, min_length=1, max_length=80)
    max_alertas_por_corrida: Optional[int] = Field(default=None, ge=1, le=50)
    marcas: Optional[List[str]] = None
    incluir_amarillos: Optional[bool] = None
    solo_tiendas_oficiales: Optional[bool] = None
    solo_adultos: Optional[bool] = None
    exigir_talla_en_stock: Optional[bool] = None
    tallas_hombre_us: Optional[List[str]] = None
    tallas_mujer_us: Optional[List[str]] = None


class RadarPreviewIn(BaseModel):
    trm: float = Field(default=3950.0, gt=0)
    live: bool = False
    live_market: bool = False


class RadarRunIn(BaseModel):
    trm: Optional[float] = Field(default=None, gt=0)
    live: bool = True
    live_market: bool = False
    dry_run: bool = False
    force_resend: bool = False


class DiscordWebhookIn(BaseModel):
    webhook_url: str = Field(min_length=30, max_length=300)


class DiscordTestIn(BaseModel):
    webhook_url: Optional[str] = Field(default=None, max_length=300)


class GeminiKeyIn(BaseModel):
    api_key: str = Field(min_length=15, max_length=250)


class GeminiTestIn(BaseModel):
    api_key: Optional[str] = Field(default=None, max_length=250)


def _get_env_path() -> str:
    return os.environ.get("ROPA_ENV_PATH") or _ENV_PATH


def _get_radar_db_path() -> str:
    return os.environ.get("ROPA_RADAR_DB_PATH") or os.path.join(_BACKEND_DIR, "radar.db")


def _save_env_var(name: str, value: str) -> None:
    path = _get_env_path()
    lines: List[str] = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    replaced = False
    out: List[str] = []
    prefix = f"{name}="
    for line in lines:
        if line.strip().startswith(prefix):
            out.append(f"{name}={value}")
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append(f"{name}={value}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def _current_config() -> Config:
    return config_from_radar(load_radar_config(get_radar_config_path()))


def _category_dims(
    cat: dict,
    category: str,
    weight_lb: Optional[float],
    dims_in: Optional[List[float]],
) -> tuple[float, Optional[List[float]]]:
    spec = cat.get("categorias", {}).get(category, {})
    w = weight_lb if weight_lb is not None else float(spec.get("peso_lb", 1.0))
    d = dims_in if dims_in is not None else spec.get("caja_in")
    return w, d


@app.get("/")
def serve_preview():
    if not os.path.exists(_PREVIEW_PATH):
        raise HTTPException(404, "Maqueta preview/index.html no encontrada.")
    return FileResponse(_PREVIEW_PATH, media_type="text/html; charset=utf-8")


@app.get("/uploads/{filename}")
def serve_upload(filename: str):
    if not _SAFE_FILENAME_RE.match(filename):
        raise HTTPException(400, "Nombre de archivo inválido.")
    file_path = os.path.join(get_uploads_dir(), filename)
    if not os.path.exists(file_path):
        raise HTTPException(404, "Imagen no encontrada.")
    ext = filename.rsplit(".", 1)[-1].lower()
    return FileResponse(file_path, media_type=_EXT_TO_MIME.get(ext, "application/octet-stream"))


@app.get("/health")
def health():
    return {"ok": True, "bodega": "Anna, TX 75409", "tienda_fisica": "Ross Dress for Less"}


@app.get("/config/vision-status")
def vision_status_endpoint():
    return {
        "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
        "model": vision_analyzer.GEMINI_MODEL,
        "local_ocr_available": local_ocr.is_available(),
    }


@app.put("/config/gemini-key")
def save_gemini_key_endpoint(body: GeminiKeyIn):
    key = body.api_key.strip()
    if any(ch in key for ch in ("\r", "\n", " ", "'", '"')):
        raise HTTPException(422, "La clave GEMINI_API_KEY contiene caracteres inválidos.")
    _save_env_var("GEMINI_API_KEY", key)
    os.environ["GEMINI_API_KEY"] = key
    return {
        "ok": True,
        "gemini_configured": True,
        "model": vision_analyzer.GEMINI_MODEL,
    }


@app.post("/config/gemini-test")
def test_gemini_key_endpoint(body: Optional[GeminiTestIn] = None):
    key = (body.api_key.strip() if body and body.api_key else os.environ.get("GEMINI_API_KEY", ""))
    return vision_analyzer.test_gemini_connection(key)


@app.get("/config/discord-status")
def discord_status_endpoint():
    rc = load_radar_config(get_radar_config_path())
    store = Store(_get_radar_db_path())
    alerts = store.list_alerts(15)
    hook = os.environ.get("DISCORD_WEBHOOK_URL", "")
    return {
        "discord_configured": bool(hook and notify.validate_discord_webhook_url(hook)),
        "bot_username": rc.get("discord", {}).get("username", "Caza Ofertas Tenis"),
        "alerts_sent_count": len(alerts),
        "recent_alerts": alerts,
    }


@app.put("/config/discord-webhook")
def save_discord_webhook_endpoint(body: DiscordWebhookIn):
    url = body.webhook_url.strip()
    if any(ch in url for ch in ("\r", "\n", " ", "'", '"')) or not notify.validate_discord_webhook_url(url):
        raise HTTPException(
            422,
            "Webhook inválido. Debe ser una URL https://discord.com/api/webhooks/...",
        )
    _save_env_var("DISCORD_WEBHOOK_URL", url)
    os.environ["DISCORD_WEBHOOK_URL"] = url
    return {"ok": True, "discord_configured": True}


@app.post("/config/discord-test")
def test_discord_webhook_endpoint(body: Optional[DiscordTestIn] = None):
    rc = load_radar_config(get_radar_config_path())
    bot_name = rc.get("discord", {}).get("username", "Caza Ofertas Tenis")
    url = (body.webhook_url.strip() if body and body.webhook_url else os.environ.get("DISCORD_WEBHOOK_URL", ""))
    return notify.send_test_message(url, username=bot_name)


@app.get("/market-price")
def market_price_endpoint(
    brand: str,
    title: str,
    sku: Optional[str] = None,
    category: str = "tenis",
    discount_vs_official: float = 0.20,
    live: bool = False,
):
    if not brand.strip() or not title.strip():
        raise HTTPException(422, "brand y title son obligatorios.")
    if not 0.0 <= discount_vs_official < 0.95:
        raise HTTPException(422, "discount_vs_official debe estar entre 0 y 0.95.")
    res = colombia_market.lookup_colombia_price(
        brand=brand,
        model_or_title=title,
        sku=sku,
        category=category,
        discount_vs_official=discount_vs_official,
        live=live,
    )
    if not res.get("official_price_cop"):
        raise HTTPException(404, "No se encontró referencia de precio en Colombia para ese modelo.")
    return res


@app.post("/evaluate")
def evaluate_endpoint(body: EvaluateIn):
    cfg = _current_config()
    if body.sales_tax_rate is not None:
        cfg.sales_tax_rate = body.sales_tax_rate
    if body.packaging_cost_cop is not None:
        cfg.packaging_cost_cop = body.packaging_cost_cop
    if body.seller_commission_pct is not None:
        cfg.seller_commission_pct = body.seller_commission_pct
    if body.seller_commission_fixed_cop is not None:
        cfg.seller_commission_fixed_cop = body.seller_commission_fixed_cop
    if body.national_shipping_cop is not None:
        cfg.national_shipping_cop = body.national_shipping_cop
    cfg.use_marketplace_fees = body.use_marketplace_fees
    cfg.customs_mode = CUSTOMS_EXEMPT if body.customs_mode == CUSTOMS_EXEMPT else CUSTOMS_TAXED

    sale = body.sale_price_cop or 0.0
    official = body.official_price_cop
    comparables = body.comparables
    market_ref = None

    if not sale and not official and body.local_prices_cop:
        sale = market_median(body.local_prices_cop) or 0.0
        comparables = len(body.local_prices_cop)

    if not sale and not official and body.brand and body.model_title:
        cat = catalog.load()
        market_ref = colombia_market.lookup_colombia_price(
            brand=body.brand,
            model_or_title=body.model_title,
            sku=body.sku,
            category=body.category,
            cat=cat,
            discount_vs_official=(
                body.discount_vs_official if body.discount_vs_official is not None else cfg.default_discount_vs_official
            ),
            live=body.live_market,
        )
        official = market_ref.get("official_price_cop")
        if comparables is None:
            comparables = market_ref.get("comparables", 0)

    if not sale and not official:
        raise HTTPException(
            422,
            "Sin precio de mercado: envía sale_price_cop, official_price_cop, local_prices_cop o brand+model_title.",
        )

    item = Item(
        price_usd=body.price_usd,
        weight_lb=body.weight_lb,
        trm=body.trm,
        sale_price_cop=sale,
        comparables=comparables if comparables is not None else len(body.local_prices_cop),
        dims_in=body.dims_in,
        us_shipping_usd=body.us_shipping_usd,
        official_price_cop=official,
        discount_vs_official=body.discount_vs_official,
    )
    ev = evaluate(item, cfg)
    band = price_band(item, cfg)
    return {
        "evaluation": asdict(ev),
        "price_band": band,
        "market_reference": market_ref,
    }


@app.post("/package")
def package_endpoint(body: PackageIn):
    return package_status(body.item_prices_usd, _current_config())


@app.post("/scans/analyze")
def analyze_scan_endpoint(body: ScanAnalyzeIn):
    tag_url = _save_base64_image(body.tag_image_b64, "tag") if body.tag_image_b64 else None
    garment_url = _save_base64_image(body.garment_image_b64, "garment") if body.garment_image_b64 else None

    analysis = vision_analyzer.analyze_ross_item(
        tag_image_b64=body.tag_image_b64,
        garment_image_b64=body.garment_image_b64,
        ocr_lines=body.ocr_lines,
        barcode=_sanitize_str(body.barcode, 64),
        api_key=os.environ.get("GEMINI_API_KEY"),
    )
    ext = analysis["extracted"]
    candidates = analysis.get("candidates", [])
    cfg = _current_config()
    cat = catalog.load()

    market_ref = None
    if ext.get("brand"):
        market_ref = colombia_market.lookup_colombia_price(
            brand=ext["brand"],
            model_or_title=ext.get("search_query_co") or ext.get("exact_model") or f"{ext['brand']} {ext.get('category') or ''}",
            sku=ext.get("style_code") or ext.get("manufacturer_upc"),
            category=ext.get("category") or "camiseta",
            cat=cat,
            discount_vs_official=cfg.default_discount_vs_official,
            live=body.live_market,
        )

    # Si Gemini + Google Search encontró un precio oficial CO específico y colombia_market solo tenía genérico de categoría
    top_cand_price = candidates[0].get("official_price_co_cop") if candidates else None
    if top_cand_price and (
        not market_ref
        or not market_ref.get("official_price_cop")
        or str(market_ref.get("source", "")).startswith("catalogo_categoria:")
    ):
        official_co = float(top_cand_price)
        market_ref = {
            "official_price_cop": round(official_co),
            "suggested_sale_cop": round(official_co * (1.0 - cfg.default_discount_vs_official)),
            "discount_vs_official": cfg.default_discount_vs_official,
            "comparables": 3,
            "source": "gemini_google_search_co",
            "query": ext.get("search_query_co") or ext.get("exact_model") or "",
            "cached": False,
        }
    else:
        official_co = market_ref.get("official_price_cop") if market_ref else None

    ev_dict = None
    band_dict = None
    if ext.get("ross_price_usd") and official_co:
        cat_name = ext.get("category") or "camiseta"
        w, d = _category_dims(cat, cat_name, None, None)
        item = Item(
            price_usd=float(ext["ross_price_usd"]),
            weight_lb=w,
            trm=body.trm,
            sale_price_cop=0.0,
            comparables=int((market_ref or {}).get("comparables", 3)),
            dims_in=d,
            official_price_cop=float(official_co),
            discount_vs_official=cfg.default_discount_vs_official,
        )
        ev_dict = asdict(evaluate(item, cfg))
        band_dict = price_band(item, cfg)

    return {
        "extracted": ext,
        "candidates": candidates,
        "citations": analysis.get("citations", []),
        "ocr_lines_detected": analysis.get("ocr_lines_detected", {"tag": [], "garment": []}),
        "photo_urls": {"foto_etiqueta_url": tag_url, "foto_prenda_url": garment_url},
        "reference_links": analysis["reference_links"],
        "market_reference": market_ref,
        "evaluation": ev_dict,
        "price_band": band_dict,
    }


@app.post("/scans")
def create_scan_endpoint(body: ScanCreateIn):
    cfg = _current_config()
    cat = catalog.load()
    tienda = "Ross"
    marca = _sanitize_str(body.marca, 80)
    categoria = (_sanitize_str(body.categoria, 40) or "camiseta").lower()
    modelo = _sanitize_str(body.modelo, 140)
    talla = _sanitize_str(body.talla, 30)
    raw_upc = _sanitize_str(body.upc, 32)
    ross_sku = _sanitize_str(body.ross_sku, 32)
    if ross_tag.is_ross_internal_barcode(raw_upc):
        ross_sku = ross_sku or raw_upc
        upc = None
    else:
        upc = raw_upc
    style_code = _sanitize_str(body.style_code, 32)
    weight_lb, dims_in = _category_dims(cat, categoria, body.weight_lb, body.dims_in)

    official_co = body.official_price_cop
    comparables = 3
    market_ref = None
    market_source = "manual" if official_co else "sin_referencia"

    if not official_co and marca:
        market_ref = colombia_market.lookup_colombia_price(
            brand=marca,
            model_or_title=modelo or f"{marca} {categoria}",
            sku=style_code or upc,
            category=categoria,
            cat=cat,
            discount_vs_official=(
                body.discount_vs_official if body.discount_vs_official is not None else cfg.default_discount_vs_official
            ),
            live=body.live_market,
        )
        official_co = market_ref.get("official_price_cop")
        comparables = int(market_ref.get("comparables", 0))
        market_source = str(market_ref.get("source", "sin_referencia"))

    ev_dict = None
    band_dict = None
    verdict = "PREGUNTAR"
    disc = body.discount_vs_official if body.discount_vs_official is not None else cfg.default_discount_vs_official
    approved_sale = None
    seller_comm = None
    profit = None
    margin = None
    anna_tx_usd = round(body.precio_usd * (1.0 + cfg.sales_tax_rate), 2)
    landed_cop = None

    if official_co:
        item = Item(
            price_usd=body.precio_usd,
            weight_lb=weight_lb,
            trm=body.trm,
            sale_price_cop=0.0,
            comparables=comparables,
            dims_in=dims_in,
            official_price_cop=float(official_co),
            discount_vs_official=disc,
        )
        ev = evaluate(item, cfg)
        band_dict = price_band(item, cfg)
        ev_dict = asdict(ev)
        verdict = ev.verdict
        approved_sale = ev.scenarios[1].sale_price_cop
        seller_comm = ev.scenarios[1].seller_commission_cop
        profit = ev.scenarios[1].profit_cop
        margin = ev.scenarios[1].margin
        anna_tx_usd = ev.anna_tx_cost_usd
        landed_cop = ev.landed_cost_cop

    links = vision_analyzer.build_reference_links(
        brand=marca, model=modelo, sku=style_code, upc=upc, category=categoria
    )

    scan = get_repo().create_scan(
        {
            "id": body.id,
            "tienda": tienda,
            "marca": marca,
            "categoria": categoria,
            "modelo": modelo,
            "talla": talla,
            "upc": upc,
            "ross_sku": ross_sku,
            "style_code": style_code,
            "is_clearance": body.is_clearance,
            "precio_usd": body.precio_usd,
            "compare_at_usd": body.compare_at_usd,
            "weight_lb": weight_lb,
            "dims_in": dims_in,
            "trm": body.trm,
            "veredicto": verdict,
            "estado_aprobacion": "pendiente",
            "precio_oficial_co_cop": official_co,
            "descuento_vs_oficial": disc if official_co else None,
            "precio_venta_aprobado_cop": approved_sale,
            "embalaje_cop": cfg.packaging_cost_cop,
            "comision_vendedor_cop": seller_comm,
            "ganancia_neta_cop": profit,
            "margen": margin,
            "anna_tx_usd": anna_tx_usd,
            "landed_cost_cop": landed_cop,
            "market_source": market_source,
            "foto_etiqueta_url": _sanitize_url(body.foto_etiqueta_url),
            "foto_prenda_url": _sanitize_url(body.foto_prenda_url),
            "google_shopping_url": _sanitize_url(body.google_shopping_url) or links["google_shopping_url"],
            "google_images_url": _sanitize_url(body.google_images_url) or links["google_images_url"],
            "mercadolibre_url": _sanitize_url(body.mercadolibre_url) or links["mercadolibre_url"],
            "analysis_mode": _sanitize_str(body.analysis_mode, 40) or "manual_ross",
            "candidates": _sanitize_candidates(body.candidates),
            "ocr_lines": _sanitize_ocr_lines(body.ocr_lines),
        }
    )
    return {
        "scan": scan,
        "evaluation": ev_dict,
        "price_band": band_dict,
        "market_reference": market_ref,
    }


@app.get("/scans")
def list_scans_endpoint(status: Optional[str] = None):
    if status and status not in ("pendiente", "aprobado", "rechazado"):
        raise HTTPException(422, "status debe ser pendiente, aprobado o rechazado.")
    cfg = _current_config()
    scans = get_repo().list_scans(status=status)
    enriched = []
    for s in scans:
        item = Item(
            price_usd=float(s["precio_usd"]),
            weight_lb=float(s["weight_lb"]),
            trm=float(s["trm"]),
            sale_price_cop=float(s["precio_venta_aprobado_cop"] or 0.0),
            comparables=3,
            dims_in=s.get("dims_in"),
            official_price_cop=float(s["precio_oficial_co_cop"]) if s.get("precio_oficial_co_cop") else None,
            discount_vs_official=s.get("descuento_vs_oficial"),
        )
        band = price_band(item, cfg)
        enriched.append({**s, "price_band": band})
    return {"scans": enriched}


@app.patch("/scans/{scan_id}/price")
def update_scan_price_endpoint(scan_id: str, body: ScanPriceUpdateIn):
    repo = get_repo()
    existing = repo.get_scan(scan_id)
    if existing is None:
        raise HTTPException(404, "Escaneo no encontrado.")
    if existing.get("estado_aprobacion") != "pendiente":
        raise HTTPException(409, "Solo se puede corregir el precio mientras el escaneo está pendiente.")

    cfg = _current_config()
    official_co = existing.get("precio_oficial_co_cop")
    disc = existing.get("descuento_vs_oficial")
    if disc is None:
        disc = cfg.default_discount_vs_official

    ev_dict = None
    band_dict = None
    verdict = "PENSARLO"
    approved_sale = existing.get("precio_venta_aprobado_cop")
    seller_comm = None
    profit = None
    margin = None
    anna_tx_usd = round(body.precio_usd * (1.0 + cfg.sales_tax_rate), 2)
    landed_cop = None

    if official_co:
        item = Item(
            price_usd=body.precio_usd,
            weight_lb=float(existing["weight_lb"]),
            trm=float(existing["trm"]),
            sale_price_cop=0.0,
            comparables=3,
            dims_in=existing.get("dims_in"),
            official_price_cop=float(official_co),
            discount_vs_official=float(disc),
        )
        ev = evaluate(item, cfg)
        band_dict = price_band(item, cfg)
        ev_dict = asdict(ev)
        verdict = ev.verdict
        approved_sale = ev.scenarios[1].sale_price_cop
        seller_comm = ev.scenarios[1].seller_commission_cop
        profit = ev.scenarios[1].profit_cop
        margin = ev.scenarios[1].margin
        anna_tx_usd = ev.anna_tx_cost_usd
        landed_cop = ev.landed_cost_cop

    updated = repo.update_scan_price(
        scan_id,
        {
            "precio_usd": body.precio_usd,
            "veredicto": verdict,
            "precio_venta_aprobado_cop": approved_sale,
            "comision_vendedor_cop": seller_comm,
            "ganancia_neta_cop": profit,
            "margen": margin,
            "anna_tx_usd": anna_tx_usd,
            "landed_cost_cop": landed_cop,
        },
    )
    return {"scan": updated, "evaluation": ev_dict, "price_band": band_dict}


@app.post("/scans/{scan_id}/review")
def review_scan_endpoint(scan_id: str, body: ScanReviewIn):
    repo = get_repo()
    existing = repo.get_scan(scan_id)
    if existing is None:
        raise HTTPException(404, "Escaneo no encontrado.")

    cfg = _current_config()
    official_co = body.official_price_cop or existing.get("precio_oficial_co_cop")
    sale_override = body.approved_sale_price_cop or 0.0
    if not official_co and not sale_override:
        raise HTTPException(422, "Indica precio_oficial_co_cop o approved_sale_price_cop para aprobar.")

    disc = body.discount_vs_official
    if disc is None:
        disc = existing.get("descuento_vs_oficial")
    if disc is None:
        disc = cfg.default_discount_vs_official

    item = Item(
        price_usd=float(existing["precio_usd"]),
        weight_lb=float(existing["weight_lb"]),
        trm=float(existing["trm"]),
        sale_price_cop=float(sale_override),
        comparables=3,
        dims_in=existing.get("dims_in"),
        official_price_cop=float(official_co) if official_co else None,
        discount_vs_official=disc,
    )
    ev = evaluate(item, cfg)
    band = price_band(item, cfg)
    base = ev.scenarios[1]

    updated = repo.review_scan(
        scan_id,
        {
            "veredicto": body.decision,
            "estado_aprobacion": "aprobado" if body.decision == "COMPRAR" else "rechazado",
            "precio_oficial_co_cop": float(official_co) if official_co else None,
            "descuento_vs_oficial": ev.discount_vs_official,
            "precio_venta_aprobado_cop": base.sale_price_cop,
            "embalaje_cop": cfg.packaging_cost_cop,
            "comision_vendedor_cop": base.seller_commission_cop,
            "ganancia_neta_cop": base.profit_cop,
            "margen": base.margin,
            "landed_cost_cop": ev.landed_cost_cop,
            "nota_equipo": _sanitize_str(body.nota_equipo, 300),
        },
    )
    return {"scan": updated, "evaluation": asdict(ev), "price_band": band}


@app.get("/packages/current")
def current_package_endpoint():
    repo = get_repo()
    cfg = _current_config()
    pkg = repo.get_or_create_open_package()
    orders = repo.list_orders(pkg["id"])
    status = package_status([float(o["precio_usd"]) for o in orders], cfg)
    return {"package": pkg, "orders": orders, "package_status": status}


@app.post("/orders")
def create_order_endpoint(body: OrderCreateIn):
    repo = get_repo()
    cfg = _current_config()
    cat = catalog.load()
    categoria = (_sanitize_str(body.categoria, 40) or "tenis").lower()
    weight_lb, dims_in = _category_dims(cat, categoria, None, None)

    sale_target = body.precio_venta_objetivo_cop
    official_co = body.precio_oficial_co_cop
    seller_comm = None
    profit = None
    if sale_target or official_co:
        item = Item(
            price_usd=body.precio_usd,
            weight_lb=weight_lb,
            trm=body.trm,
            sale_price_cop=float(sale_target or 0.0),
            comparables=3,
            dims_in=dims_in,
            us_shipping_usd=body.envio_eeuu_usd,
            official_price_cop=float(official_co) if official_co else None,
            discount_vs_official=cfg.default_discount_vs_official,
        )
        ev = evaluate(item, cfg)
        sale_target = ev.scenarios[1].sale_price_cop
        seller_comm = ev.scenarios[1].seller_commission_cop
        profit = ev.scenarios[1].profit_cop

    order = repo.create_order(
        {
            "origen": body.origen,
            "escaneo_id": _sanitize_str(body.escaneo_id, 64),
            "oferta_url": _sanitize_str(body.oferta_url, 500),
            "sku": _sanitize_str(body.sku, 40),
            "tienda": _sanitize_str(body.tienda, 80) or "Ross",
            "marca": _sanitize_str(body.marca, 80) or "Marca",
            "modelo": _sanitize_str(body.modelo, 160),
            "categoria": categoria,
            "talla": _sanitize_str(body.talla, 30),
            "precio_usd": body.precio_usd,
            "envio_eeuu_usd": body.envio_eeuu_usd,
            "precio_oficial_co_cop": official_co,
            "precio_venta_objetivo_cop": sale_target,
            "embalaje_cop": cfg.packaging_cost_cop,
            "comision_vendedor_cop": seller_comm,
            "ganancia_estimada_cop": profit,
        }
    )
    pkg = repo.get_or_create_open_package()
    orders = repo.list_orders(pkg["id"])
    return {
        "order": order,
        "package_status": package_status([float(o["precio_usd"]) for o in orders], cfg),
    }


@app.patch("/orders/{order_id}/status")
def update_order_status_endpoint(order_id: str, body: OrderStatusIn):
    updated = get_repo().update_order_status(order_id, body.estado, body.precio_venta_cop)
    if updated is None:
        raise HTTPException(404, "Pedido no encontrado.")
    return {"order": updated}


@app.delete("/orders/{order_id}")
def delete_order_endpoint(order_id: str):
    if not get_repo().delete_order(order_id):
        raise HTTPException(404, "Pedido no encontrado.")
    return {"ok": True}


@app.post("/packages/current/ship")
def ship_package_endpoint():
    return get_repo().ship_open_package()


@app.get("/config/radar")
def get_radar_config_endpoint():
    return load_radar_config(get_radar_config_path())


@app.put("/config/radar")
def update_radar_config_endpoint(body: RadarConfigUpdateIn):
    path = get_radar_config_path()
    rc = load_radar_config(path)
    if body.sales_tax_rate is not None:
        rc.setdefault("bodega", {})["sales_tax_rate"] = body.sales_tax_rate
    for k in ("shipping_per_lb_usd", "insurance_rate", "duty_rate", "vat_rate", "customs_mode"):
        v = getattr(body, k)
        if v is not None:
            rc.setdefault("logistica", {})[k] = v
    for k in (
        "packaging_cost_cop",
        "seller_commission_pct",
        "seller_commission_fixed_cop",
        "national_shipping_cop",
        "default_discount_under_official_co",
    ):
        v = getattr(body, k)
        if v is not None:
            rc.setdefault("venta_colombia", {})[k] = v
    for k in (
        "min_discount_pct",
        "min_profit_cop",
        "incluir_amarillos",
        "solo_tiendas_oficiales",
        "solo_adultos",
        "exigir_talla_en_stock",
    ):
        v = getattr(body, k)
        if v is not None:
            rc.setdefault("filtros", {})[k] = v
    for size_field in ("tallas_hombre_us", "tallas_mujer_us"):
        raw_list = getattr(body, size_field)
        if raw_list is not None:
            norm_sizes: List[str] = []
            for entry in raw_list[:10]:
                norm = sizes.normalize_size_us(str(entry))
                if norm and 4.0 <= float(norm) <= 15.0 and norm not in norm_sizes:
                    norm_sizes.append(norm)
            if norm_sizes:
                rc.setdefault("filtros", {})[size_field] = norm_sizes
    if body.username is not None:
        clean_user = _sanitize_str(body.username, 80)
        if clean_user:
            rc.setdefault("discord", {})["username"] = clean_user
    if body.max_alertas_por_corrida is not None:
        rc.setdefault("discord", {})["max_alertas_por_corrida"] = int(body.max_alertas_por_corrida)
    if body.marcas is not None:
        allowed = {"Nike", "Jordan", "Adidas"}
        cleaned_brands = [b for b in body.marcas if b in allowed]
        if cleaned_brands:
            rc["marcas"] = cleaned_brands

    with open(path, "w", encoding="utf-8") as f:
        json.dump(rc, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return rc


def _evaluate_radar_offers(
    offers: List[Any],
    rc: dict,
    cfg: Config,
    cat: dict,
    trm: float,
    live_market: bool,
    radar_db_path: Optional[str] = None,
    check_live_stock: bool = False,
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    bot_name = rc.get("discord", {}).get("username", "Caza Ofertas Tenis")
    include_yellow = bool(rc.get("filtros", {}).get("incluir_amarillos", False))
    rentables: List[Dict[str, Any]] = []
    filtrados: List[Dict[str, Any]] = []
    for o in offers:
        deal = assess(
            offer=o,
            cat=cat,
            trm=trm,
            cfg=cfg,
            radar_cfg=rc,
            db_path=radar_db_path,
            live_market=live_market,
            check_live_stock=check_live_stock,
        )
        if deal is None:
            filtrados.append({
                "title": o.title,
                "sku": o.sku,
                "store": o.store,
                "price_usd": o.price_usd,
                "reason": "Niños, descuento menor al mínimo o fuera de marcas/categoría",
            })
            continue
        passes = deal.is_100_rentable or (
            include_yellow
            and deal.ev.verdict in {"COMPRAR", "PENSARLO"}
            and not deal.size_check_reason
        )
        if passes:
            alert = notify.alert_fields(deal, username=bot_name)
            rentables.append({
                "key": o.key,
                "sku": deal.sku,
                "brand": deal.brand,
                "gender": deal.gender,
                "matching_sizes": deal.matching_sizes,
                "title": o.title,
                "store": o.store,
                "price_usd": o.price_usd,
                "old_price_usd": o.old_price_usd,
                "discount_us": round(deal.discount, 4),
                "official_price_co_cop": deal.official_price_co_cop,
                "our_sale_price_cop": deal.our_sale_price_cop,
                "profit_cop": deal.ev.scenarios[1].profit_cop,
                "seller_commission_cop": deal.ev.scenarios[1].seller_commission_cop,
                "alert": alert,
                "discord_embed": notify.discord_payload(alert),
            })
        else:
            filtrados.append({
                "title": o.title,
                "sku": o.sku,
                "store": o.store,
                "price_usd": o.price_usd,
                "profit_cop": deal.ev.scenarios[1].profit_cop,
                "reason": deal.size_check_reason
                or f"Ganancia libre ${deal.ev.scenarios[1].profit_cop:,.0f} COP < mínimo ${cfg.min_profit_cop:,.0f} COP",
            })
    return rentables, filtrados


@app.post("/radar/preview")
def radar_preview_endpoint(body: RadarPreviewIn):
    rc = load_radar_config(get_radar_config_path())
    cfg = config_from_radar(rc)
    cat = catalog.load()

    sources: List[Dict[str, Any]] = []
    if body.live:
        offers, sources = official_scrapers.scrape_official_sneakers_with_report(rc)
    else:
        with open(_DEFAULT_SNEAKER_FIXTURE, encoding="utf-8") as f:
            offers = gs.parse(json.load(f))
        sources = [{"source": "fixture local de prueba", "ok": True, "offers_found": len(offers), "error": None}]

    rentables, filtrados = _evaluate_radar_offers(
        offers,
        rc,
        cfg,
        cat,
        trm=body.trm,
        live_market=body.live_market,
        radar_db_path=_get_radar_db_path(),
        check_live_stock=body.live,
    )
    return {
        "trm": body.trm,
        "min_profit_cop": cfg.min_profit_cop,
        "min_discount_pct": rc.get("filtros", {}).get("min_discount_pct", 0.20),
        "sources": sources,
        "rentables": rentables,
        "filtrados": filtrados,
    }


@app.post("/radar/run")
def radar_run_endpoint(body: RadarRunIn):
    hook = os.environ.get("DISCORD_WEBHOOK_URL", "")
    if not body.dry_run and (not hook or not notify.validate_discord_webhook_url(hook)):
        raise HTTPException(
            422,
            "Configura primero un DISCORD_WEBHOOK_URL válido antes de enviar ofertas a Discord.",
        )

    rc = load_radar_config(get_radar_config_path())
    cfg = config_from_radar(rc)
    cat = catalog.load()
    trm = body.trm if body.trm else trm_api.today()
    db_path = _get_radar_db_path()
    store = Store(db_path)

    if body.live:
        offers, sources = official_scrapers.scrape_official_sneakers_with_report(rc)
    else:
        with open(_DEFAULT_SNEAKER_FIXTURE, encoding="utf-8") as f:
            offers = gs.parse(json.load(f))
        sources = [{"source": "fixture local de prueba", "ok": True, "offers_found": len(offers), "error": None}]

    for o in offers:
        store.record(o.key, o.price_usd)

    rentables, filtrados = _evaluate_radar_offers(
        offers,
        rc,
        cfg,
        cat,
        trm=trm,
        live_market=body.live_market,
        radar_db_path=db_path,
        check_live_stock=body.live,
    )

    discord_cfg = rc.get("discord", {})
    max_alerts = int(discord_cfg.get("max_alertas_por_corrida", 15))
    sleep_sec = float(discord_cfg.get("rate_limit_sleep_sec", 1.5))

    sent_alerts: List[Dict[str, Any]] = []
    skipped_dup = 0
    for item in rentables:
        key = item["key"]
        price_usd = float(item["price_usd"])
        if not body.force_resend and not store.should_alert(key, price_usd):
            skipped_dup += 1
            continue
        if not body.dry_run:
            notify.send(item["alert"], sleep_sec=sleep_sec)
            store.mark_alerted(key, price_usd)
        sent_alerts.append(item)
        if len(sent_alerts) >= max_alerts:
            break

    return {
        "ok": True,
        "dry_run": body.dry_run,
        "trm": trm,
        "sources": sources,
        "reviewed_count": len(offers),
        "profitable_count": len(rentables),
        "sent_count": len(sent_alerts),
        "skipped_duplicate_count": skipped_dup,
        "sent_alerts": sent_alerts,
        "filtrados": filtrados,
    }


@app.delete("/radar/alerts")
def clear_radar_alerts_endpoint():
    cleared = Store(_get_radar_db_path()).clear_alerts()
    return {"ok": True, "cleared": cleared}
