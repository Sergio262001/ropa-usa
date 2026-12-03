"""Scraper sano y gratuito de descuentos en tenis (Nike/Jordan y Adidas US / DTLR autorizado).

No usa proxies residenciales, Playwright Stealth ni APIs de pago.
Consulta páginas públicas oficiales de Nike (__NEXT_DATA__) y endpoints públicos de
tiendas autorizadas con pausas entre peticiones, User-Agent estándar y diagnóstico por fuente.
"""
from __future__ import annotations

import html as html_lib
import json
import re
import time
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

from radar import sizes
from radar.google_shopping import Offer

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

NIKE_SALE_PAGES: List[Tuple[str, str, Optional[str]]] = [
    ("nike.com (Hombre Sale)", "https://www.nike.com/w/mens-sale-shoes-3yaepznik1zy7ok", "men"),
    ("nike.com (Mujer Sale)", "https://www.nike.com/w/womens-sale-shoes-3yaepz5e1x6zy7ok", "women"),
    ("nike.com (Jordan Sale)", "https://www.nike.com/w/sale-jordan-shoes-37eefz3yaepzy7ok", None),
    ("nike.com (Sale General)", "https://www.nike.com/w/sale-shoes-3yaepzy7ok", None),
]
NIKE_GTINS_URL = "https://api.nike.com/deliver/available_gtins/v3?filter=styleColor({sku})&filter=merchGroup(US)"

# Endpoints heredados (para pruebas unitarias / respaldo)
NIKE_BROWSE_URL = "https://api.nike.com/cic/browse/v2"
NIKE_SALE_SHOES_ENDPOINT = (
    "/product_feed/rollup_threads/v2"
    "?filter=marketplace(US)&filter=language(en)&filter=employeePrice(false)"
    "&filter=attributeIds(5b21a62a-0503-400c-8336-3ccfbff2a684,16633190-45e5-4830-a068-232ac7aea82c)"
    "&anchor={anchor}&count={count}&consumerChannelId=d9a5bc42-4b9c-4976-858a-f159cf99c647"
)

DTLR_SALE_URL = "https://www.dtlr.com/collections/sale/products.json?limit=100"
ADIDAS_PLP_URL = "https://www.adidas.com/api/plp/content-engine"
SIXPM_ADIDAS_PAGES: List[Tuple[str, str, Optional[str]]] = [
    ("6pm.com (Adidas Hombre)", "https://www.6pm.com/adidas-mens-shoes?s=percentOff/desc/", "men"),
    ("6pm.com (Adidas Mujer)", "https://www.6pm.com/adidas-womens-shoes?s=percentOff/desc/", "women"),
]

_NEXT_DATA_RE = re.compile(
    r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
_SIXPM_STATE_RE = re.compile(
    r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\});?\s*</script>",
    re.IGNORECASE | re.DOTALL,
)
_JSON_LD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)

_NON_SHOE_TERMS = (
    "shirt", "tee", "hoodie", "jacket", "pant", "pants", "short", "shorts",
    "sock", "socks", "hat", "cap", "beanie", "bag", "backpack", "fleece",
    "jersey", "vest", "tracksuit", "pullover", "sweatshirt", "bra", "legging",
)
_SHOE_TERMS = (
    "shoe", "shoes", "sneaker", "sneakers", "footwear", "running", "jordan",
    "dunk", "air max", "air force", "ultraboost", "samba", "gazelle", "campus",
    "superstar", "forum", "nmd", "adizero", "spezial", "vapormax", "pegasus",
    "vomero", "metcon", "cortez", "blazer", "huarache", "kobe", "lebron",
    "sabrina", "ja 1", "ja 2", "a.e.", "harden", "dame", "kd",
)


def _http_get_text(url: str, timeout: int = 15, extra_headers: Optional[Dict[str, str]] = None) -> str:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/json,text/plain,*/*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def _http_get_json(url: str, timeout: int = 15, extra_headers: Optional[Dict[str, str]] = None) -> dict:
    return json.loads(_http_get_text(url, timeout=timeout, extra_headers=extra_headers))


def _normalize_nike_url(raw_url: str) -> str:
    if not raw_url:
        return ""
    u = raw_url.replace("{countryLang}", "").strip()
    if u.startswith("http"):
        return u
    if not u.startswith("/"):
        u = "/" + u
    return f"https://www.nike.com{u}"


def _extract_sku_from_link(url: str) -> Optional[str]:
    m = re.search(r"/([A-Z0-9]{4,10}-[A-Z0-9]{2,5})(?:[/?#]|$)", url or "", re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m2 = re.search(r"/([A-Z0-9]{5,8})\.html", url or "", re.IGNORECASE)
    return m2.group(1).upper() if m2 else None


def _float_or_none(val: Any) -> Optional[float]:
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        clean = re.sub(r"[^0-9.]", "", val)
        if clean:
            try:
                return float(clean)
            except ValueError:
                return None
    return None


def _nike_wall_item_to_offer(p: dict, default_gender: Optional[str] = None) -> Optional[Offer]:
    ptype = p.get("productType")
    if ptype and str(ptype).upper() != "FOOTWEAR":
        return None
    copy_obj = p.get("copy") or {}
    title = str(copy_obj.get("title") or p.get("title") or "").strip()
    subtitle = str(copy_obj.get("subTitle") or p.get("subtitle") or "").strip()
    if not title:
        return None
    full_title = f"{title} {subtitle}".strip() if subtitle and subtitle.lower() not in title.lower() else title
    low_t = full_title.lower()
    if "nike" not in low_t and "jordan" not in low_t:
        full_title = f"Nike {full_title}"

    prices = p.get("prices") or p.get("price") or {}
    current = _float_or_none(prices.get("currentPrice"))
    initial = _float_or_none(prices.get("initialPrice") or prices.get("fullPrice"))
    if not current or current <= 0:
        return None

    sku = p.get("productCode") or p.get("id")
    pdp = p.get("pdpUrl")
    raw_url = pdp.get("url") or pdp.get("path") or "" if isinstance(pdp, dict) else str(pdp or p.get("url") or "")
    link = _normalize_nike_url(raw_url)
    if not sku:
        sku = _extract_sku_from_link(link)

    imgs = p.get("colorwayImages") or p.get("images") or {}
    thumb = imgs.get("squarishURL") or imgs.get("portraitURL")
    key = f"nike:{sku}" if sku else f"nike:{link or full_title}"
    gender = sizes.detect_gender(full_title, fallback=default_gender)
    return Offer(
        key=key,
        title=full_title,
        price_usd=float(current),
        old_price_usd=float(initial) if initial and initial > current else None,
        store="nike.com",
        link=link,
        thumbnail=thumb,
        official="nike",
        sku=str(sku) if sku else None,
        category="tenis",
        gender=gender,
    )


def parse_nike_next_data_html(html_text: str, default_gender: Optional[str] = None) -> List[Offer]:
    """Extrae tenis en rebaja desde el bloque __NEXT_DATA__ de nike.com/w/..."""
    m = _NEXT_DATA_RE.search(html_text or "")
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError:
        return []

    wall = (
        data.get("props", {})
        .get("pageProps", {})
        .get("initialState", {})
        .get("Wall", {})
    )
    groupings = wall.get("productGroupings") or []
    offers: List[Offer] = []
    seen = set()
    for grp in groupings:
        if not isinstance(grp, dict):
            continue
        for p in grp.get("products") or []:
            if not isinstance(p, dict):
                continue
            offer = _nike_wall_item_to_offer(p, default_gender=default_gender)
            if offer and offer.key not in seen:
                seen.add(offer.key)
                offers.append(offer)
    return offers


def parse_nike_payload(payload: dict) -> List[Offer]:
    """Convierte respuestas JSON de Nike (product_feed v2 o productGroupings) en Offer."""
    groupings = (
        payload.get("productGroupings")
        or payload.get("Wall", {}).get("productGroupings")
        or []
    )
    if groupings:
        offers: List[Offer] = []
        for grp in groupings:
            for p in grp.get("products") or []:
                offer = _nike_wall_item_to_offer(p)
                if offer:
                    offers.append(offer)
        return offers

    products = payload.get("data", {}).get("products", {}).get("products", [])
    if not products and isinstance(payload.get("objects"), list):
        products = payload["objects"]

    offers = []
    for p in products:
        title = (p.get("title") or "").strip()
        subtitle = (p.get("subtitle") or "").strip()
        full_title = f"{title} {subtitle}".strip() if subtitle and subtitle.lower() not in title.lower() else title
        if not full_title:
            continue

        price_info = p.get("price") or {}
        current = price_info.get("currentPrice")
        full_price = price_info.get("fullPrice")
        if not isinstance(current, (int, float)) or current <= 0:
            continue

        colorways = p.get("colorways") or []
        sku = (colorways[0].get("pid") if colorways and isinstance(colorways[0], dict) else None) or p.get("id")
        raw_url = p.get("url") or ""
        if colorways and isinstance(colorways[0], dict) and colorways[0].get("pdpUrl"):
            raw_url = colorways[0]["pdpUrl"]
        link = _normalize_nike_url(raw_url)
        if not sku:
            sku = _extract_sku_from_link(link)

        images = p.get("images") or {}
        thumb = images.get("squarishURL") or images.get("portraitURL")
        if not thumb and colorways and isinstance(colorways[0], dict):
            thumb = (colorways[0].get("images") or {}).get("squarishURL")

        key = f"nike:{sku}" if sku else f"nike:{link or full_title}"
        offers.append(Offer(
            key=key,
            title=full_title,
            price_usd=float(current),
            old_price_usd=float(full_price) if isinstance(full_price, (int, float)) and full_price > current else None,
            store="nike.com",
            link=link,
            thumbnail=thumb,
            official="nike",
            sku=str(sku) if sku else None,
            category="tenis",
        ))
    return offers


def parse_adidas_payload(payload: dict) -> List[Offer]:
    """Convierte la respuesta pública de adidas.com/api/plp/content-engine en objetos Offer."""
    items = payload.get("raw", {}).get("itemList", {}).get("items", [])
    if not items:
        items = payload.get("itemList", {}).get("items", [])

    offers: List[Offer] = []
    for it in items:
        title = (it.get("displayName") or it.get("title") or "").strip()
        if not title:
            continue
        sale_price = it.get("salePrice")
        orig_price = it.get("price")
        if not isinstance(sale_price, (int, float)) or sale_price <= 0:
            continue
        old_price = float(orig_price) if isinstance(orig_price, (int, float)) and orig_price > sale_price else None

        sku = it.get("productId") or it.get("modelId")
        raw_link = it.get("link") or ""
        link = raw_link if raw_link.startswith("http") else (f"https://www.adidas.com{raw_link}" if raw_link else "")
        img = it.get("image")
        thumb = img.get("src") if isinstance(img, dict) else (img if isinstance(img, str) else None)

        if "adidas" not in title.lower():
            title = f"adidas {title}"

        key = f"adidas:{sku}" if sku else f"adidas:{link or title}"
        offers.append(Offer(
            key=key,
            title=title,
            price_usd=float(sale_price),
            old_price_usd=old_price,
            store="adidas.com",
            link=link,
            thumbnail=thumb,
            official="adidas",
            sku=str(sku) if sku else None,
            category="tenis",
        ))
    return offers


def parse_shopify_products_payload(
    payload: dict,
    store_domain: str = "dtlr.com",
    official_key: str = "dtlr",
) -> List[Offer]:
    """Extrae tenis en rebaja desde un feed público Shopify (/products.json)."""
    products = payload.get("products") or []
    offers: List[Offer] = []
    for p in products:
        if not isinstance(p, dict):
            continue
        raw_title = str(p.get("title") or "").strip()
        if not raw_title:
            continue
        vendor = str(p.get("vendor") or "").strip()
        ptype = str(p.get("product_type") or "").lower()
        tags_raw = p.get("tags") or []
        tags_txt = " ".join(tags_raw).lower() if isinstance(tags_raw, list) else str(tags_raw).lower()
        hay = f"{raw_title.lower()} {ptype} {tags_txt}"

        if any(term in hay for term in _NON_SHOE_TERMS):
            continue
        is_shoe = ("shoe" in ptype or "footwear" in ptype or "sneaker" in ptype) or any(
            term in hay for term in _SHOE_TERMS
        )
        if not is_shoe:
            continue

        variants = p.get("variants") or []
        chosen = None
        full_title = (
            f"{vendor} {raw_title}".strip()
            if vendor and vendor.lower() not in raw_title.lower()
            else raw_title
        )
        gender = sizes.detect_gender(full_title)
        avail_sizes: List[str] = []
        for v in variants:
            if not isinstance(v, dict):
                continue
            price = _float_or_none(v.get("price"))
            comp = _float_or_none(v.get("compare_at_price"))
            if price and price > 0 and comp and comp > price:
                is_avail = bool(v.get("available", True))
                if chosen is None or (is_avail and not chosen[0].get("available", True)):
                    chosen = (v, price, comp)
                if is_avail:
                    size_raw = str(v.get("option1") or v.get("title") or "").strip()
                    for tok in sizes.extract_dual_sizes(size_raw, None, gender):
                        if tok not in avail_sizes:
                            avail_sizes.append(tok)
        if chosen is None:
            continue

        v, price, comp = chosen
        handle = str(p.get("handle") or "").strip()
        link = f"https://www.{store_domain}/products/{handle}" if handle else ""
        imgs = p.get("images") or []
        thumb = imgs[0].get("src") if imgs and isinstance(imgs[0], dict) else None
        sku = str(v.get("sku") or p.get("id") or "").strip() or None
        key = f"{official_key}:{sku}" if sku else f"{official_key}:{link or full_title}"

        offers.append(Offer(
            key=key,
            title=full_title,
            price_usd=price,
            old_price_usd=comp,
            store=store_domain,
            link=link,
            thumbnail=thumb,
            official=official_key,
            sku=sku,
            category="tenis",
            gender=gender,
            available_sizes_us=avail_sizes or None,
        ))
    return offers


def _collect_json_ld_products(node: Any, out: List[Dict[str, Any]]) -> None:
    if isinstance(node, list):
        for el in node:
            _collect_json_ld_products(el, out)
        return
    if not isinstance(node, dict):
        return
    t = str(node.get("@type") or "").lower()
    if t == "product":
        out.append(node)
        return
    if t == "itemlist" and isinstance(node.get("itemListElement"), list):
        for el in node["itemListElement"]:
            if isinstance(el, dict) and "item" in el:
                _collect_json_ld_products(el["item"], out)
            else:
                _collect_json_ld_products(el, out)
        return
    if isinstance(node.get("@graph"), list):
        _collect_json_ld_products(node["@graph"], out)


def parse_json_ld_offers(html_text: str, store_key: str, store_name: str) -> List[Offer]:
    """Extrae productos de bloques JSON-LD públicos como respaldo sano si cambia el JSON principal."""
    products: List[Dict[str, Any]] = []
    for raw in _JSON_LD_RE.findall(html_text or ""):
        cleaned = html_lib.unescape(raw).strip()
        if not cleaned:
            continue
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            continue
        _collect_json_ld_products(data, products)

    offers: List[Offer] = []
    for p in products:
        title = str(p.get("name") or "").strip()
        if not title:
            continue
        raw_offers = p.get("offers")
        if isinstance(raw_offers, list):
            offer_obj = raw_offers[0] if raw_offers and isinstance(raw_offers[0], dict) else {}
        elif isinstance(raw_offers, dict):
            offer_obj = raw_offers
        else:
            offer_obj = {}

        price = _float_or_none(offer_obj.get("price") or offer_obj.get("lowPrice"))
        if not price or price <= 0:
            continue
        old_price = _float_or_none(offer_obj.get("highPrice"))
        if not old_price and isinstance(offer_obj.get("priceSpecification"), dict):
            old_price = _float_or_none(offer_obj["priceSpecification"].get("price"))
        if old_price is not None and old_price <= price:
            old_price = None

        sku = p.get("sku") or p.get("mpn") or p.get("productID")
        link = str(p.get("url") or offer_obj.get("url") or "")
        img = p.get("image")
        thumb = img[0] if isinstance(img, list) and img else (img if isinstance(img, str) else None)
        key = f"{store_key}:{sku}" if sku else f"{store_key}:{link or title}"

        offers.append(Offer(
            key=key,
            title=title,
            price_usd=price,
            old_price_usd=old_price,
            store=store_name,
            link=link,
            thumbnail=thumb,
            official=store_key,
            sku=str(sku) if sku else None,
            category="tenis",
        ))
    return offers


def _scrape_nike_with_report(
    max_pages: int = 2,
    delay_sec: float = 2.0,
    timeout_sec: int = 15,
    fetcher: Optional[Callable[[str], dict]] = None,
) -> Tuple[List[Offer], List[Dict[str, Any]]]:
    reports: List[Dict[str, Any]] = []
    out: List[Offer] = []

    if fetcher is not None:
        count = 24
        for page in range(max_pages):
            anchor = page * count
            endpoint = NIKE_SALE_SHOES_ENDPOINT.format(anchor=anchor, count=count)
            params = urllib.parse.urlencode({
                "queryid": "products",
                "anonymousId": "RopaUSA0001",
                "country": "us",
                "endpoint": endpoint,
                "language": "en",
                "localizedRangeStr": "{lowestPrice}—{highestPrice}",
            })
            try:
                payload = fetcher(f"{NIKE_BROWSE_URL}?{params}")
                batch = parse_nike_payload(payload)
                out.extend(batch)
                reports.append({"source": f"nike.com pág {page + 1}", "ok": True, "offers_found": len(batch), "error": None})
                if len(batch) < count:
                    break
            except Exception as exc:
                reports.append({"source": f"nike.com pág {page + 1}", "ok": False, "offers_found": 0, "error": str(exc)})
                break
            if page + 1 < max_pages and delay_sec > 0:
                time.sleep(delay_sec)
        return out, reports

    pages = NIKE_SALE_PAGES[: max(1, min(len(NIKE_SALE_PAGES), max_pages))]
    for idx, (label, url, default_gender) in enumerate(pages):
        try:
            html_text = _http_get_text(url, timeout=timeout_sec)
            batch = parse_nike_next_data_html(html_text, default_gender=default_gender)
            if not batch:
                batch = parse_json_ld_offers(html_text, "nike", "nike.com")
            out.extend(batch)
            reports.append({"source": label, "ok": True, "offers_found": len(batch), "error": None})
        except Exception as exc:
            reports.append({"source": label, "ok": False, "offers_found": 0, "error": str(exc)})
        if idx + 1 < len(pages) and delay_sec > 0:
            time.sleep(delay_sec)
    return out, reports


def fetch_nike_live_stock(
    offer: Offer,
    timeout_sec: int = 12,
    html_fetcher: Optional[Callable[[str], str]] = None,
    gtins_fetcher: Optional[Callable[[str], dict]] = None,
) -> Tuple[Optional[str], List[str]]:
    """Consulta stock real por talla en vivo en Nike (PDP __NEXT_DATA__ + available_gtins/v3)."""
    if not offer.link or not offer.sku:
        return offer.gender, []
    try:
        html_text = (html_fetcher or (lambda u: _http_get_text(u, timeout=timeout_sec)))(offer.link)
        m = _NEXT_DATA_RE.search(html_text or "")
        if not m:
            return offer.gender, []
        data = json.loads(m.group(1))
        sp = (
            data.get("props", {})
            .get("pageProps", {})
            .get("selectedProduct", {})
        )
        raw_genders = sp.get("genders") or []
        detected_gender = sizes.detect_gender(
            offer.title, fallback=offer.gender, raw_genders=raw_genders
        )
        if detected_gender == "kids":
            return "kids", []

        gtin_url = NIKE_GTINS_URL.format(sku=urllib.parse.quote(str(offer.sku)))
        gtins_payload = (gtins_fetcher or (lambda u: _http_get_json(u, timeout=timeout_sec)))(gtin_url)
        in_stock_gtins = set()
        for obj in gtins_payload.get("objects") or []:
            if obj.get("available") is True and str(obj.get("level") or "").upper() != "OOS":
                g = str(obj.get("gtin") or "").strip()
                if g:
                    in_stock_gtins.add(g)
                    in_stock_gtins.add(g.lstrip("0"))

        available_tokens: List[str] = []
        for sz in sp.get("sizes") or []:
            if not isinstance(sz, dict):
                continue
            sz_gtins = set()
            for gobj in sz.get("gtins") or []:
                gval = str((gobj or {}).get("gtin") or "").strip()
                if gval:
                    sz_gtins.add(gval)
                    sz_gtins.add(gval.lstrip("0"))
            if sz_gtins & in_stock_gtins:
                for tok in sizes.extract_dual_sizes(
                    str(sz.get("label") or ""),
                    str(sz.get("localizedLabel") or ""),
                    detected_gender,
                ):
                    if tok not in available_tokens:
                        available_tokens.append(tok)
        return detected_gender, available_tokens
    except Exception:
        return offer.gender, []


def scrape_nike_sale_shoes(
    max_pages: int = 2,
    delay_sec: float = 2.0,
    timeout_sec: int = 15,
    fetcher: Optional[Callable[[str], dict]] = None,
) -> List[Offer]:
    """Escanea de forma sana las rebajas de tenis en nike.com (Nike + Jordan)."""
    offers, _ = _scrape_nike_with_report(
        max_pages=max_pages, delay_sec=delay_sec, timeout_sec=timeout_sec, fetcher=fetcher
    )
    return offers


def parse_6pm_initial_state_html(html_text: str, default_gender: Optional[str] = None) -> List[Offer]:
    """Extrae tenis en rebaja desde window.__INITIAL_STATE__ de 6pm.com (outlet oficial Amazon/Zappos)."""
    m = _SIXPM_STATE_RE.search(html_text or "")
    if not m:
        return []
    try:
        state = json.loads(m.group(1))
    except json.JSONDecodeError:
        return []

    items = (state.get("products") or {}).get("list") or []
    offers: List[Offer] = []
    seen = set()
    for it in items:
        if not isinstance(it, dict):
            continue
        ptype = str(it.get("productType") or "").strip().lower()
        if ptype and "shoe" not in ptype and "footwear" not in ptype:
            continue
        brand_raw = str(it.get("brandName") or "").strip()
        brand_low = brand_raw.lower()
        if not any(b in brand_low for b in ("adidas", "nike", "jordan")):
            continue
        name = str(it.get("productName") or "").strip()
        if not name:
            continue
        full_title = name if brand_low in name.lower() else f"{brand_raw} {name}".strip()
        if "adidas" in brand_low and "adidas" not in full_title.lower():
            full_title = f"adidas {full_title}"

        price = _float_or_none(it.get("price"))
        orig = _float_or_none(it.get("originalPrice"))
        if not price or price <= 0 or not orig or orig <= price:
            continue

        raw_genders = it.get("txAttrFacet_Gender") or []
        gender = sizes.detect_gender(full_title, fallback=default_gender, raw_genders=raw_genders)
        if gender == "kids":
            continue

        rel_url = str(it.get("productUrl") or it.get("productSeoUrl") or "").strip()
        link = rel_url if rel_url.startswith("http") else (f"https://www.6pm.com{rel_url}" if rel_url else "")
        sku = str(it.get("styleId") or it.get("productId") or "").strip() or None
        img_id = str(it.get("msaImageId") or "").strip()
        thumb = f"https://m.media-amazon.com/images/I/{img_id}._AC_SR768,576_.jpg" if img_id else it.get("thumbnailImageUrl")

        key = f"6pm:{sku}" if sku else f"6pm:{link or full_title}"
        if key in seen:
            continue
        seen.add(key)

        offers.append(Offer(
            key=key,
            title=full_title,
            price_usd=float(price),
            old_price_usd=float(orig),
            store="6pm.com",
            link=link,
            thumbnail=thumb,
            official="6pm",
            sku=sku,
            category="tenis",
            gender=gender,
        ))
    return offers


def fetch_6pm_live_stock(
    offer: Offer,
    timeout_sec: int = 12,
    html_fetcher: Optional[Callable[[str], str]] = None,
) -> Tuple[Optional[str], List[str]]:
    """Consulta stock real por talla y color en vivo desde 6pm.com."""
    if not offer.link:
        return offer.gender, []
    try:
        html_text = (html_fetcher or (lambda u: _http_get_text(u, timeout=timeout_sec)))(offer.link)
        m = _SIXPM_STATE_RE.search(html_text or "")
        if not m:
            return offer.gender, []
        state = json.loads(m.group(1))
        detail = (state.get("product") or {}).get("detail") or {}
        raw_genders = detail.get("genders") or []
        detected_gender = sizes.detect_gender(
            offer.title, fallback=offer.gender, raw_genders=raw_genders
        )
        if detected_gender == "kids":
            return "kids", []

        color_match = re.search(r"/color/(\d+)", offer.link)
        target_color = color_match.group(1) if color_match else None

        sizing = detail.get("sizing") or {}
        dim_map = sizing.get("dimensionIdToName") or {}
        size_dim = "d3"
        for k, v in dim_map.items():
            if str(v).strip().lower() == "size":
                size_dim = k
                break

        val_map = {
            str(entry.get("id")): str(entry.get("value") or "")
            for entry in (sizing.get("allValues") or [])
            if isinstance(entry, dict) and entry.get("id") is not None
        }

        available_tokens: List[str] = []
        for row in sizing.get("stockData") or []:
            if not isinstance(row, dict):
                continue
            if target_color and str(row.get("color") or "") != target_color:
                continue
            try:
                on_hand = int(float(row.get("onHand") or 0))
            except (TypeError, ValueError):
                on_hand = 0
            if on_hand <= 0:
                continue
            val_id = str(row.get(size_dim) or "")
            raw_size = val_map.get(val_id, "")
            if not raw_size:
                continue
            for tok in sizes.extract_dual_sizes(raw_size, None, detected_gender):
                if tok not in available_tokens:
                    available_tokens.append(tok)
        return detected_gender, available_tokens
    except Exception:
        return offer.gender, []


def _scrape_adidas_with_report(
    max_pages: int = 2,
    delay_sec: float = 2.0,
    timeout_sec: int = 15,
    fetcher: Optional[Callable[[str], dict]] = None,
) -> Tuple[List[Offer], List[Dict[str, Any]]]:
    reports: List[Dict[str, Any]] = []
    out: List[Offer] = []

    if fetcher is not None:
        page_size = 48
        for page in range(max_pages):
            params = urllib.parse.urlencode({"sitePath": "us", "query": "shoes-sale", "start": page * page_size})
            try:
                payload = fetcher(f"{ADIDAS_PLP_URL}?{params}")
                batch = parse_adidas_payload(payload)
                out.extend(batch)
                reports.append({"source": f"adidas.com pág {page + 1}", "ok": True, "offers_found": len(batch), "error": None})
                if len(batch) < page_size:
                    break
            except Exception as exc:
                reports.append({"source": f"adidas.com pág {page + 1}", "ok": False, "offers_found": 0, "error": str(exc)})
                break
            if page + 1 < max_pages and delay_sec > 0:
                time.sleep(delay_sec)
        return out, reports

    pages = SIXPM_ADIDAS_PAGES[: max(2, min(len(SIXPM_ADIDAS_PAGES), max_pages))]
    for idx, (label, url, default_gender) in enumerate(pages):
        try:
            html_text = _http_get_text(url, timeout=timeout_sec)
            batch = parse_6pm_initial_state_html(html_text, default_gender=default_gender)
            out.extend(batch)
            reports.append({"source": label, "ok": True, "offers_found": len(batch), "error": None})
        except Exception as exc:
            reports.append({"source": label, "ok": False, "offers_found": 0, "error": str(exc)})
        if idx + 1 < len(pages) and delay_sec > 0:
            time.sleep(delay_sec)

    return out, reports


def scrape_adidas_sale_shoes(
    max_pages: int = 2,
    delay_sec: float = 2.0,
    timeout_sec: int = 15,
    fetcher: Optional[Callable[[str], dict]] = None,
) -> List[Offer]:
    """Escanea de forma sana las rebajas de tenis Adidas / tiendas autorizadas US."""
    offers, _ = _scrape_adidas_with_report(
        max_pages=max_pages, delay_sec=delay_sec, timeout_sec=timeout_sec, fetcher=fetcher
    )
    return offers


def scrape_official_sneakers_with_report(
    radar_cfg: dict,
    nike_fetcher: Optional[Callable[[str], dict]] = None,
    adidas_fetcher: Optional[Callable[[str], dict]] = None,
) -> Tuple[List[Offer], List[Dict[str, Any]]]:
    """Ejecuta los scrapers sanos y retorna (ofertas_únicas, reportes_por_fuente)."""
    sc = radar_cfg.get("scraper", {})
    delay = float(sc.get("request_delay_sec", 2.0))
    timeout = int(sc.get("timeout_sec", 15))
    max_pages = int(sc.get("max_pages_per_store", 2))

    raw_offers: List[Offer] = []
    reports: List[Dict[str, Any]] = []

    nike_offers, nike_rep = _scrape_nike_with_report(
        max_pages=max_pages, delay_sec=delay, timeout_sec=timeout, fetcher=nike_fetcher
    )
    raw_offers.extend(nike_offers)
    reports.extend(nike_rep)

    if delay > 0:
        time.sleep(delay)

    adidas_offers, adidas_rep = _scrape_adidas_with_report(
        max_pages=max_pages, delay_sec=delay, timeout_sec=timeout, fetcher=adidas_fetcher
    )
    raw_offers.extend(adidas_offers)
    reports.extend(adidas_rep)

    seen = set()
    unique: List[Offer] = []
    for o in raw_offers:
        if o.key in seen:
            continue
        seen.add(o.key)
        unique.append(o)
    return unique, reports


def scrape_official_sneakers(
    radar_cfg: dict,
    nike_fetcher: Optional[Callable[[str], dict]] = None,
    adidas_fetcher: Optional[Callable[[str], dict]] = None,
) -> List[Offer]:
    """Ejecuta los scrapers sanos de Nike/Jordan y Adidas respetando pausas y deduplicación."""
    offers, _ = scrape_official_sneakers_with_report(
        radar_cfg, nike_fetcher=nike_fetcher, adidas_fetcher=adidas_fetcher
    )
    return offers
