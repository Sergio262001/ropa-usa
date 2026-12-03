"""Parser especializado en etiquetas de Ross Dress for Less.

Reglas clave de Ross:
- El código de barras de 12 dígitos que empieza por `400...` es interno de Ross:
  se captura en `ross_internal_code` y se DESCARTA de `manufacturer_upc` para no
  contaminar la búsqueda del producto en Colombia.
- Distingue `COMPARE AT` (precio retail referencia) vs. precio Ross regular vs.
  sticker rojo/rosa de rebaja (`REDUCED`, `CLEARANCE`, `MARKDOWN`), incluso si el
  OCR separa la palabra (`REDUCED`) y el precio (`$59.00`) en líneas consecutivas.
- Aísla los precios de la Foto 1 (etiqueta Ross) para que carteles de pared en la
  Foto 2 (prenda/tenis) no alteren el precio de compra.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence

from app import catalog

_PRICE_RE = re.compile(r"\$\s?(\d{1,4}(?:[.,]\d{2})?)(?![\d?.,])")
_SIZE_RE = re.compile(r"(?:SIZE|SZ|TALLA)[:\s]*([A-Z0-9./]+(?:\s?X\s?\d{2})?)")
_WAIST_RE = re.compile(r"\b(\d{2}\s?X\s?\d{2})\b")
_STYLE_NIKE_RE = re.compile(r"\b([A-Z0-9]{6}-\d{3})\b")
_STYLE_ADIDAS_RE = re.compile(r"\b([A-Z]{2}\d{4})\b")
_DEPT_CODE_RE = re.compile(r"\b(D\d{3,4})")

_LETTER_SIZES = {"XXS", "XS", "S", "M", "L", "XL", "XXL", "2XL", "3XL", "1X", "2X", "3X"}
_DEPARTMENTS = ("MENS", "MEN'S", "WOMENS", "WOMEN'S", "JUNIORS", "KIDS", "BOYS", "GIRLS", "FOOTWEAR", "ATHLETIC")
_CLEARANCE_WORDS = ("REDUCED", "CLEARANCE", "MARKDOWN", "REBAJA", "NOW ")


def is_ross_internal_barcode(code: Optional[str]) -> bool:
    """Detecta códigos internos propietarios de Ross (ej. 12 dígitos empezando en 400 o D1052)."""
    if not code:
        return False
    clean = re.sub(r"[\s-]", "", code.strip().upper())
    if len(clean) == 12 and clean.isdigit() and clean.startswith("400"):
        return True
    if re.match(r"^[DC]\d{3,4}$", clean):
        return True
    return False


def valid_upc_check_digit(code: str) -> bool:
    """Valida dígito de control UPC-A (12 dígitos) o EAN-13 (13 dígitos)."""
    digits = re.sub(r"\s+", "", code or "")
    if len(digits) not in (12, 13) or not digits.isdigit():
        return False
    nums = [int(ch) for ch in digits]
    check = nums[-1]
    body = list(reversed(nums[:-1]))
    total = sum(v * (3 if i % 2 == 0 else 1) for i, v in enumerate(body))
    return (10 - (total % 10)) % 10 == check


def extract_style_code(text: str) -> Optional[str]:
    """Extrae código de estilo/SKU del fabricante (ej. CW2288-111, JH6789)."""
    upper = (text or "").upper()
    m_nike = _STYLE_NIKE_RE.search(upper)
    if m_nike:
        return m_nike.group(1)
    m_adi = _STYLE_ADIDAS_RE.search(upper)
    if m_adi:
        cand = m_adi.group(1)
        if not cand.startswith(("SZ", "XL", "XS", "SS")):
            return cand
    return None


def _extract_size(upper: str) -> Optional[str]:
    m = _SIZE_RE.search(upper)
    if m:
        val = m.group(1).replace(" ", "")
        if not re.match(r"^\d{2}-\d{2}$", val):
            return val
    w = _WAIST_RE.search(upper)
    if w:
        return w.group(1).replace(" ", "")
    stripped = upper.strip()
    return stripped if stripped in _LETTER_SIZES else None


def parse_ross_tag(
    lines: Sequence[str],
    barcode: Optional[str] = None,
    cat: Optional[dict] = None,
    garment_lines: Sequence[str] = (),
) -> Dict[str, Any]:
    """Analiza líneas OCR de Foto 1 (etiqueta Ross) y Foto 2 (prenda/marca) + código de barras."""
    cat = cat or catalog.load()
    ross_prices: List[float] = []
    clearance_prices: List[float] = []
    compare_prices: List[float] = []

    ross_internal_code: Optional[str] = None
    manufacturer_upc: Optional[str] = None
    style_code: Optional[str] = None
    size: Optional[str] = None
    department: Optional[str] = None

    tag_candidates: List[str] = [str(l) for l in lines if l is not None]
    garment_candidates: List[str] = [str(l) for l in garment_lines if l is not None]
    joined_all = " ".join(tag_candidates + garment_candidates)

    if barcode:
        bc = re.sub(r"[\s-]", "", barcode.strip())
        if is_ross_internal_barcode(bc):
            ross_internal_code = bc
        elif valid_upc_check_digit(bc):
            manufacturer_upc = bc

    pending_kind: Optional[str] = None
    for raw in tag_candidates:
        line = raw.strip()
        if not line:
            continue
        upper = line.upper()
        found_prices = [float(m.replace(",", ".")) for m in _PRICE_RE.findall(line)]

        if "COMPARE" in upper or "COMP AT" in upper:
            if found_prices:
                compare_prices.extend(found_prices)
                pending_kind = None
            else:
                pending_kind = "compare"
        elif any(w in upper for w in _CLEARANCE_WORDS):
            if found_prices:
                clearance_prices.extend(found_prices)
                pending_kind = None
            else:
                pending_kind = "clearance"
        elif found_prices:
            if pending_kind == "compare":
                compare_prices.extend(found_prices)
            elif pending_kind == "clearance":
                clearance_prices.extend(found_prices)
            else:
                ross_prices.extend(found_prices)
            pending_kind = None
        else:
            pending_kind = None

    for raw in tag_candidates + garment_candidates:
        line = raw.strip()
        if not line:
            continue
        upper = line.upper()
        digits = re.sub(r"\s+", "", "".join(ch for ch in line if ch.isdigit() or ch == " "))
        if digits and (len(line) - len(digits) <= 4):
            if is_ross_internal_barcode(digits):
                ross_internal_code = ross_internal_code or digits
            elif len(digits) in (12, 13) and valid_upc_check_digit(digits):
                manufacturer_upc = manufacturer_upc or digits

        if not style_code:
            style_code = extract_style_code(upper)
        if not size:
            size = _extract_size(upper)
        if not department:
            dept_m = _DEPT_CODE_RE.search(upper)
            if dept_m:
                department = dept_m.group(1)
            else:
                for d in _DEPARTMENTS:
                    if d in upper:
                        department = d
                        break

    is_clearance = False
    regular_ross_price: Optional[float] = None
    ross_price: Optional[float] = None
    compare_at: Optional[float] = max(compare_prices) if compare_prices else None

    if clearance_prices:
        is_clearance = True
        ross_price = min(clearance_prices)
        if ross_prices:
            regular_ross_price = max(ross_prices)
    elif len(ross_prices) >= 2:
        if compare_at is not None:
            is_clearance = True
            ross_price = min(ross_prices)
            regular_ross_price = max(ross_prices)
        else:
            compare_at = max(ross_prices)
            ross_price = min(ross_prices)
    elif len(ross_prices) == 1:
        ross_price = ross_prices[0]

    brand = catalog.detect_brand(joined_all, cat)
    category = catalog.detect_category(joined_all)
    model_match = catalog.detect_official_model_price(cat, brand, joined_all) if brand else None
    exact_model = model_match[0].title() if model_match else None
    query_parts = [p for p in (brand, exact_model, style_code or manufacturer_upc, category) if p]

    return {
        "tienda": "Ross",
        "ross_price_usd": ross_price,
        "regular_ross_price_usd": regular_ross_price,
        "compare_at_usd": compare_at,
        "is_clearance": is_clearance,
        "ross_internal_code": ross_internal_code,
        "manufacturer_upc": manufacturer_upc,
        "style_code": style_code,
        "brand": brand,
        "exact_model": exact_model,
        "category": category,
        "size": size,
        "department": department,
        "search_query": " ".join(query_parts) if query_parts else None,
    }
