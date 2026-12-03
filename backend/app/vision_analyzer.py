"""Motor híbrido de análisis de etiquetas y prendas de Ross Dress for Less.

Combina:
1. OCR Local offline (`local_ocr.py` con rapidocr-onnxruntime) sobre Foto 1 (etiqueta Ross)
   y Foto 2 (prenda/lengüeta) para no fallar nunca en silencio.
2. Parser especializado de etiquetas Ross (`ross_tag.py`) que aísla el código interno `400...`.
3. Gemini Vision + Google Search Grounding (`gemini-4-hydrogen`, `store=False`,
   `tools=[{"type": "google_search"}]`, `response_format` JSON Schema) devolviendo el
   Top 3 de modelos exactos candidatos con su precio oficial en Colombia.
4. Enlaces 1-clic a Google Shopping CO, MercadoLibre CO, Google Imágenes y Lens.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from app import catalog, colombia_market, local_ocr, ross_tag

GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_API_REVISION = "2026-05-20"
GEMINI_MODEL = "gemini-4-hydrogen"
GEMINI_FALLBACK_MODELS = ("gemini-4-hydrogen", "gemini-3.5-flash-lite", "gemini-4-neon", "gemini-4-carbon")

_DATA_URL_RE = re.compile(r"^data:(image/(?:jpeg|png|webp));base64,(.+)$", re.IGNORECASE | re.DOTALL)

_CANDIDATE_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "brand": {"type": "string"},
        "exact_model": {"type": "string"},
        "colorway": {"type": ["string", "null"]},
        "style_code": {"type": ["string", "null"]},
        "category": {
            "type": "string",
            "enum": ["tenis", "sudadera", "chaqueta", "jean", "polo", "camiseta", "pantalon", "pantaloneta"],
        },
        "official_price_co_cop": {"type": ["number", "null"], "description": "Precio oficial estimado o verificado en Colombia en COP."},
        "confidence": {"type": "number"},
        "reason": {"type": ["string", "null"]},
        "reference_url": {"type": ["string", "null"]},
    },
    "required": ["brand", "exact_model", "category", "confidence"],
}

ROSS_VISION_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "ross_price_usd": {"type": ["number", "null"], "description": "Precio final a pagar en Ross USD (si hay sticker rojo/rosa de rebaja, usar el precio rebajado)."},
        "compare_at_usd": {"type": ["number", "null"], "description": "Precio Compare At / retail de referencia en la etiqueta Ross."},
        "is_clearance": {"type": "boolean", "description": "True si la etiqueta tiene sticker rojo/rosa de REDUCED o CLEARANCE."},
        "ross_internal_code": {"type": ["string", "null"], "description": "Código de barras interno de Ross (12 dígitos empezando por 400 o código D/C)."},
        "manufacturer_upc": {"type": ["string", "null"], "description": "Código UPC/EAN real de la etiqueta original de la marca/caja/lengüeta (NUNCA el 400... de Ross)."},
        "style_code": {"type": ["string", "null"], "description": "Código de estilo o SKU del fabricante (ej. CW2288-111, JH6789)."},
        "brand": {"type": ["string", "null"], "description": "Marca comercial principal detectada."},
        "exact_model": {"type": ["string", "null"], "description": "Nombre exacto del modelo ganador #1."},
        "colorway": {"type": ["string", "null"], "description": "Color principal o combinación de colores visible."},
        "category": {
            "type": ["string", "null"],
            "enum": ["tenis", "sudadera", "chaqueta", "jean", "polo", "camiseta", "pantalon", "pantaloneta", None],
        },
        "size": {"type": ["string", "null"], "description": "Talla visible en la etiqueta Ross o en la prenda."},
        "search_query_co": {"type": ["string", "null"], "description": "Consulta exacta recomendada para buscar este producto en tiendas de Colombia."},
        "needs_model_confirmation": {"type": "boolean", "description": "True si la confianza del modelo #1 es < 0.80 o hay modelos visualmente muy cercanos."},
        "candidates": {
            "type": "array",
            "maxItems": 3,
            "items": _CANDIDATE_SCHEMA,
            "description": "Top 1 a 3 modelos candidatos ordenados de mayor a menor probabilidad.",
        },
        "confidence": {"type": "number", "description": "Confianza global de 0.0 a 1.0."},
        "notes": {"type": ["string", "null"], "description": "Observaciones breves útiles para los admins en Colombia."},
    },
    "required": ["is_clearance", "needs_model_confirmation", "confidence"],
}

_ROSS_PROMPT = (
    "Eres un experto autenticador y tasador evaluando mercancía en tiendas Ross Dress for Less (EE. UU.) para reventa en Colombia.\n"
    "Analiza las imágenes adjuntas (Foto 1: etiqueta de Ross; Foto 2: prenda/tenis y/o etiqueta de marca/lengüeta):\n"
    "1. Lee el precio final de Ross (si tiene sticker rojo/rosa REDUCED/CLEARANCE, toma el menor como ross_price_usd y marca is_clearance=true).\n"
    "2. Lee el precio COMPARE AT si aparece en la etiqueta Ross.\n"
    "3. IMPORTANTE: los códigos de barras de 12 dígitos que empiezan por 400 son internos de Ross: ponlos en ross_internal_code, NUNCA en manufacturer_upc.\n"
    "4. Identifica visualmente (y con códigos visibles o Google Search) exactamente qué modelo de tenis o prenda es (ej. 'Nike Air Max Plus' vs 'Nike Air Force 1' vs 'Nike Court Vision', 'Adidas Ultraboost Light').\n"
    "5. Devuelve en `candidates` el Top 1 a 3 de modelos exactos probables con su código SKU/style_code, precio oficial en tiendas de Colombia (COP) encontrado en Google Search y URL de referencia.\n"
    "6. Marca `needs_model_confirmation=true` si la confianza del modelo #1 es menor a 0.80 o si hay duda visual entre dos gamas de precio distintas.\n"
    "Responde estrictamente en el JSON del esquema."
)


def parse_data_url_image(b64_or_data_url: str, default_mime: str = "image/jpeg") -> Tuple[str, str]:
    """Separa (mime_type, base64_limpio) validando únicamente formatos de imagen soportados."""
    raw = (b64_or_data_url or "").strip()
    m = _DATA_URL_RE.match(raw)
    if m:
        return m.group(1).lower(), re.sub(r"\s+", "", m.group(2))
    return default_mime, re.sub(r"\s+", "", raw)


def _extract_interaction_output(resp: dict) -> Tuple[Dict[str, Any], List[Dict[str, str]]]:
    texts: List[str] = []
    citations: List[Dict[str, str]] = []
    seen_urls = set()

    for step in resp.get("steps", []):
        if step.get("type") == "model_output":
            for part in step.get("content", []):
                if part.get("type") == "text" and part.get("text"):
                    texts.append(str(part["text"]))
                for ann in part.get("annotations", []) or []:
                    if ann.get("type") == "url_citation" and ann.get("url"):
                        url = str(ann["url"])
                        if url not in seen_urls:
                            seen_urls.add(url)
                            citations.append({"title": str(ann.get("title") or url), "url": url})

    raw_text = "".join(texts).strip() or str(resp.get("output_text") or "").strip()
    if not raw_text:
        raise ValueError("Respuesta vacía de Gemini Interactions")
    return json.loads(raw_text), citations


def _post_gemini_interaction(payload: Dict[str, Any], api_key: str, timeout: int = 35) -> dict:
    req = urllib.request.Request(
        GEMINI_INTERACTIONS_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
            "Api-Revision": GEMINI_API_REVISION,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"Gemini HTTP {exc.code}: {detail}") from exc


def _is_transient_capacity_error(exc: Exception) -> bool:
    msg = str(exc)
    return any(tok in msg for tok in ("HTTP 503", "HTTP 429", "HTTP 404", "service_unavailable", "RESOURCE_EXHAUSTED", "not_found"))


def _call_gemini_interactions(
    images: List[Tuple[str, str]],
    prompt: str,
    api_key: str,
    timeout: int = 20,
    use_google_search: bool = True,
) -> Tuple[Dict[str, Any], List[Dict[str, str]]]:
    inputs: List[Dict[str, Any]] = [{"type": "text", "text": prompt}]
    for mime, b64 in images:
        inputs.append({"type": "image", "data": b64, "mime_type": mime})

    last_exc: Optional[Exception] = None
    for model_name in GEMINI_FALLBACK_MODELS:
        base_payload: Dict[str, Any] = {
            "model": model_name,
            "store": False,
            "input": inputs,
            "response_format": {
                "type": "text",
                "mime_type": "application/json",
                "schema": ROSS_VISION_SCHEMA,
            },
        }
        if use_google_search:
            try:
                resp = _post_gemini_interaction(
                    {**base_payload, "tools": [{"type": "google_search"}]}, api_key, timeout
                )
                return _extract_interaction_output(resp)
            except Exception as exc:
                # Si Google Search falla (ej. 429 en tier gratuito), reintenta el mismo modelo sin tools
                last_exc = exc
        try:
            resp = _post_gemini_interaction(base_payload, api_key, timeout)
            return _extract_interaction_output(resp)
        except Exception as exc:
            last_exc = exc
            if _is_transient_capacity_error(exc):
                continue
            raise
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("No hay modelos Gemini configurados.")


def test_gemini_connection(api_key: str, timeout: int = 15) -> Dict[str, Any]:
    """Verifica con una llamada mínima si la GEMINI_API_KEY responde en Gemini."""
    if not (api_key or "").strip():
        return {"ok": False, "message": "La clave GEMINI_API_KEY está vacía."}
    last_err = "Sin respuesta"
    for model_name in GEMINI_FALLBACK_MODELS:
        try:
            resp = _post_gemini_interaction(
                {"model": model_name, "store": False, "input": "Responde exactamente OK."},
                api_key.strip(),
                timeout=timeout,
            )
            txt = ""
            for step in resp.get("steps", []):
                if step.get("type") == "model_output":
                    for p in step.get("content", []):
                        if p.get("type") == "text":
                            txt += str(p.get("text") or "")
            return {"ok": True, "message": f"Conexión exitosa con {model_name}: {txt.strip()[:60]}"}
        except Exception as exc:
            last_err = str(exc)
            if _is_transient_capacity_error(exc):
                continue
            return {"ok": False, "message": last_err}
    return {"ok": False, "message": last_err}


def build_reference_links(
    brand: Optional[str],
    model: Optional[str],
    sku: Optional[str] = None,
    upc: Optional[str] = None,
    category: Optional[str] = None,
    image_public_url: Optional[str] = None,
) -> Dict[str, str]:
    """Genera enlaces directos a Google Shopping CO, MercadoLibre CO, Google Imágenes y Lens."""
    clean_upc = None if ross_tag.is_ross_internal_barcode(upc) else upc
    parts = [p for p in (brand, model or category, sku or clean_upc) if p]
    query = " ".join(parts).strip() or "ropa deportiva"
    encoded_plus = urllib.parse.quote_plus(query)
    slug = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-") or "ropa"

    lens_url = (
        f"https://lens.google.com/uploadbyurl?url={urllib.parse.quote_plus(image_public_url)}"
        if image_public_url and image_public_url.startswith("http")
        else "https://lens.google.com/"
    )
    return {
        "query": query,
        "google_shopping_url": f"https://www.google.com/search?tbm=shop&gl=co&hl=es&q={encoded_plus}",
        "google_images_url": f"https://www.google.com/search?tbm=isch&gl=co&hl=es&q={encoded_plus}",
        "mercadolibre_url": f"https://listado.mercadolibre.com.co/{slug}",
        "google_lens_url": lens_url,
    }


def _normalize_vision_result(raw: Any) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, str]]]:
    if raw is None:
        return None, []
    if isinstance(raw, tuple) and len(raw) == 2 and isinstance(raw[0], dict):
        return raw[0], list(raw[1] or [])
    if isinstance(raw, dict):
        return raw, []
    return None, []


def analyze_ross_item(
    tag_image_b64: Optional[str] = None,
    garment_image_b64: Optional[str] = None,
    ocr_lines: Optional[Sequence[str]] = None,
    barcode: Optional[str] = None,
    api_key: Optional[str] = None,
    image_public_url: Optional[str] = None,
    fetcher: Optional[Callable[[List[Tuple[str, str]], str, str], Any]] = None,
    use_local_ocr: bool = True,
) -> Dict[str, Any]:
    """Ejecuta OCR local + parser Ross + Gemini Vision (Top 3 candidatos + Google Search)."""
    cat = catalog.load()

    tag_ocr: List[str] = [str(x) for x in (ocr_lines or []) if str(x).strip()]
    garment_ocr: List[str] = []
    if use_local_ocr:
        if tag_image_b64 and not tag_ocr:
            tag_ocr = local_ocr.extract_text_from_base64(tag_image_b64)
        if garment_image_b64:
            garment_ocr = local_ocr.extract_text_from_base64(garment_image_b64)

    parsed = ross_tag.parse_ross_tag(tag_ocr, barcode=barcode, cat=cat, garment_lines=garment_ocr)

    images: List[Tuple[str, str]] = []
    for img in (tag_image_b64, garment_image_b64):
        if img and img.strip():
            images.append(parse_data_url_image(img))

    key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY")
    vision_data: Optional[Dict[str, Any]] = None
    citations: List[Dict[str, str]] = []
    vision_error: Optional[str] = None
    mode = "local_ocr_ross" if (tag_ocr or garment_ocr) else "ross_parser_fallback"

    if images and (key or fetcher is not None):
        prompt = _ROSS_PROMPT
        if tag_ocr:
            prompt += "\nOCR Foto 1 (etiqueta Ross): " + " | ".join(tag_ocr)
        if garment_ocr:
            prompt += "\nOCR Foto 2 (prenda/lengüeta): " + " | ".join(garment_ocr)
        if barcode:
            prompt += f"\nCódigo de barras leído: {barcode}"
        call_fn = fetcher or (lambda imgs, pr, k: _call_gemini_interactions(imgs, pr, k))
        try:
            raw_res = call_fn(images, prompt, key or "")
            vision_data, citations = _normalize_vision_result(raw_res)
            if vision_data:
                mode = "gemini_vision"
        except Exception as exc:
            vision_error = str(exc)

    merged: Dict[str, Any] = {
        "tienda": "Ross",
        "analysis_mode": mode,
        "local_ocr_used": bool(tag_ocr or garment_ocr),
        "vision_error": vision_error,
        "ross_price_usd": parsed["ross_price_usd"],
        "regular_ross_price_usd": parsed.get("regular_ross_price_usd"),
        "compare_at_usd": parsed["compare_at_usd"],
        "is_clearance": bool(parsed["is_clearance"]),
        "ross_internal_code": parsed["ross_internal_code"],
        "manufacturer_upc": parsed["manufacturer_upc"],
        "style_code": parsed["style_code"],
        "brand": parsed["brand"],
        "exact_model": parsed.get("exact_model"),
        "colorway": None,
        "category": parsed["category"] or "camiseta",
        "size": parsed["size"],
        "department": parsed["department"],
        "confidence": 0.65 if parsed["ross_price_usd"] else 0.25,
        "needs_model_confirmation": True,
        "notes": None,
    }

    candidates: List[Dict[str, Any]] = []
    if vision_data:
        for k in (
            "ross_price_usd",
            "compare_at_usd",
            "ross_internal_code",
            "manufacturer_upc",
            "style_code",
            "brand",
            "exact_model",
            "colorway",
            "category",
            "size",
            "notes",
        ):
            if vision_data.get(k) not in (None, ""):
                merged[k] = vision_data[k]
        if "is_clearance" in vision_data:
            merged["is_clearance"] = bool(vision_data["is_clearance"])
        if isinstance(vision_data.get("confidence"), (int, float)):
            merged["confidence"] = float(vision_data["confidence"])

        for cand in (vision_data.get("candidates") or [])[:3]:
            if not isinstance(cand, dict):
                continue
            sc = cand.get("style_code")
            if ross_tag.is_ross_internal_barcode(sc):
                sc = None
            candidates.append({
                "brand": cand.get("brand") or merged.get("brand") or "",
                "exact_model": cand.get("exact_model") or "",
                "colorway": cand.get("colorway"),
                "style_code": sc,
                "category": cand.get("category") or merged.get("category") or "camiseta",
                "official_price_co_cop": cand.get("official_price_co_cop"),
                "confidence": float(cand.get("confidence") or 0.0),
                "reason": cand.get("reason"),
                "reference_url": cand.get("reference_url"),
            })

        if candidates:
            top = candidates[0]
            merged["brand"] = merged.get("brand") or top.get("brand")
            merged["exact_model"] = merged.get("exact_model") or top.get("exact_model")
            merged["style_code"] = merged.get("style_code") or top.get("style_code")
            merged["category"] = merged.get("category") or top.get("category")
            if "needs_model_confirmation" in vision_data:
                merged["needs_model_confirmation"] = bool(vision_data["needs_model_confirmation"])
            else:
                merged["needs_model_confirmation"] = float(top.get("confidence", 0.0)) < 0.80
        elif "needs_model_confirmation" in vision_data:
            merged["needs_model_confirmation"] = bool(vision_data["needs_model_confirmation"])
        else:
            merged["needs_model_confirmation"] = float(merged["confidence"]) < 0.80

    # Blindaje estricto contra códigos internos 400... de Ross
    if ross_tag.is_ross_internal_barcode(merged.get("manufacturer_upc")):
        merged["ross_internal_code"] = merged["ross_internal_code"] or merged["manufacturer_upc"]
        merged["manufacturer_upc"] = None

    # Si no hubo candidatos de Gemini Vision, armar candidato base con OCR + catálogo CO
    if not candidates and merged.get("brand"):
        cat_name = merged.get("category") or "camiseta"
        mkt = colombia_market.lookup_colombia_price(
            brand=merged["brand"],
            model_or_title=merged.get("exact_model") or f"{merged['brand']} {cat_name}",
            sku=merged.get("style_code") or merged.get("manufacturer_upc"),
            category=cat_name,
            cat=cat,
            live=False,
        )
        candidates.append({
            "brand": merged["brand"],
            "exact_model": merged.get("exact_model") or f"{merged['brand']} {cat_name.capitalize()} (estimado OCR)",
            "colorway": merged.get("colorway"),
            "style_code": merged.get("style_code"),
            "category": cat_name,
            "official_price_co_cop": mkt.get("official_price_cop"),
            "confidence": float(merged["confidence"]),
            "reason": "Detectado por OCR local + catálogo base (activa Gemini Vision para confirmar el modelo exacto).",
            "reference_url": None,
        })
        merged["needs_model_confirmation"] = True

    search_query = (
        (vision_data.get("search_query_co") if vision_data else None)
        or " ".join(
            p
            for p in (
                merged.get("brand"),
                merged.get("exact_model") or merged.get("category"),
                merged.get("style_code") or merged.get("manufacturer_upc"),
            )
            if p
        )
        or parsed.get("search_query")
    )
    merged["search_query_co"] = search_query

    links = build_reference_links(
        brand=merged.get("brand"),
        model=merged.get("exact_model"),
        sku=merged.get("style_code"),
        upc=merged.get("manufacturer_upc"),
        category=merged.get("category"),
        image_public_url=image_public_url,
    )
    return {
        "extracted": merged,
        "candidates": candidates,
        "citations": citations,
        "ocr_lines_detected": {"tag": tag_ocr, "garment": garment_ocr},
        "reference_links": links,
    }
