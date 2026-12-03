"""Filtro estricto de público adulto (0% niños) y tallas comerciales en Colombia."""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence

DEFAULT_MEN_SIZES_US = ["8.5", "9"]     # Hombre Colombia 40 (CO = EU - 2)
DEFAULT_WOMEN_SIZES_US = ["6.5", "7"]   # Mujer Colombia 36 (CO = EU - 2)

_KIDS_TITLE_RE = re.compile(
    r"(?:"
    r"\b(?:baby|toddler|infant|crib|little\s+kids?|big\s+kids?|older\s+kids?|"
    r"younger\s+kids?|kids'?|youth|preschool|pre-school|grade\s+school|junior|"
    r"boys'?|girls'?|niñ[oa]s?|beb[eé]s?)\b"
    r"|(?:\b(?:gs|ps|td|bg|bp|bt)\b)"
    r"|\((?:gs|ps|td)\)"
    r")",
    re.IGNORECASE,
)

_WOMEN_TITLE_RE = re.compile(r"\b(?:women'?s?|wmns|woman|mujer(?:es)?|dama)\b", re.IGNORECASE)
_MEN_TITLE_RE = re.compile(r"\b(?:men'?s?|man|hombre(?:s)?|caballero)\b", re.IGNORECASE)
_SANDAL_TITLE_RE = re.compile(
    r"\b(?:slides?|sandals?|flip[- ]?flops?|clogs?|mules?|slippers?|chanclas?|sandalias?)\b",
    re.IGNORECASE,
)


def is_sandal_or_slide(title: str) -> bool:
    """Retorna True si el título corresponde a sandalias, chanclas o zuecos (no tenis cerrados)."""
    return bool(_SANDAL_TITLE_RE.search(title or ""))

# Equivalencia estándar Colombia (CO = EU - 2)
_MEN_US_TO_CO: Dict[str, str] = {
    "7": "38", "7.5": "38.5", "8": "39", "8.5": "40", "9": "40.5",
    "9.5": "41", "10": "42", "10.5": "42.5", "11": "43", "11.5": "43.5", "12": "44",
}
_WOMEN_US_TO_CO: Dict[str, str] = {
    "5": "34", "5.5": "34.5", "6": "35", "6.5": "36", "7": "36.5",
    "7.5": "37", "8": "37.5", "8.5": "38", "9": "38.5", "9.5": "39", "10": "40",
}


def is_kids_product(
    title: str,
    gender: Optional[str] = None,
    raw_genders: Optional[Sequence[str]] = None,
) -> bool:
    """Retorna True si el tenis corresponde a bebé, toddler o niños."""
    if gender and gender.strip().lower() == "kids":
        return True
    if _KIDS_TITLE_RE.search(title or ""):
        return True
    if raw_genders:
        norm = {str(g).strip().upper() for g in raw_genders if g}
        kids_tags = {"BOYS", "GIRLS", "KIDS", "INFANT", "TODDLER", "CHILD"}
        adult_tags = {"MEN", "WOMEN", "UNISEX", "ADULT"}
        if (norm & kids_tags) and not (norm & adult_tags):
            return True
    return False


def detect_gender(
    title: str,
    fallback: Optional[str] = None,
    raw_genders: Optional[Sequence[str]] = None,
) -> str:
    """Clasifica el tenis en 'kids', 'women', 'men' o 'unisex'."""
    if is_kids_product(title, gender=fallback, raw_genders=raw_genders):
        return "kids"
    if raw_genders:
        norm = {str(g).strip().upper() for g in raw_genders if g}
        has_m = "MEN" in norm
        has_w = "WOMEN" in norm
        if has_w and not has_m:
            return "women"
        if has_m and not has_w:
            return "men"
        if has_m and has_w:
            return "unisex"
    t = title or ""
    if _WOMEN_TITLE_RE.search(t) and not _MEN_TITLE_RE.search(t):
        return "women"
    if _MEN_TITLE_RE.search(t):
        return "men"
    if fallback and fallback.strip().lower() in ("men", "women", "unisex", "kids"):
        return fallback.strip().lower()
    return "unisex"


def normalize_size_us(raw: str) -> Optional[str]:
    """Normaliza una talla US ('9.0', 'US 9', 'M 9', 'W 6.5') -> '9' o '6.5'."""
    if raw is None:
        return None
    s = str(raw).strip().upper()
    s = re.sub(r"\b(?:US|MENS?|WOMENS?|M|W)\b", "", s)
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    if not m:
        return None
    val = float(m.group(1))
    if val < 3.5 or val > 16.0:
        return None
    return str(int(val)) if val.is_integer() else f"{val:g}"


def extract_dual_sizes(label: str, localized: Optional[str] = None, gender: str = "unisex") -> List[str]:
    """Extrae tallas preservando prefijos M/W en etiquetas duales de Nike ('W 7 / M 5.5')."""
    out: List[str] = []
    loc = (localized or "").upper()
    pairs = re.findall(r"\b([MW])\s*(\d+(?:\.\d+)?)\b", loc)
    if pairs:
        for prefix, num in pairs:
            norm = normalize_size_us(num)
            if norm:
                out.append(f"{prefix} {norm}")
        return out

    norm = normalize_size_us(label or loc)
    if not norm:
        return out
    if gender == "men":
        return [f"M {norm}"]
    if gender == "women":
        return [f"W {norm}"]
    return [norm]


def us_to_co_label(size_us: str, gender: str) -> str:
    """Devuelve etiqueta clara 'US X (CO Y)' según equivalencia Colombia."""
    norm = normalize_size_us(size_us) or size_us
    table = _WOMEN_US_TO_CO if gender == "women" else _MEN_US_TO_CO
    co = table.get(norm)
    return f"US {norm} (CO {co})" if co else f"US {norm}"


def _parse_available_token(token: str) -> tuple[Optional[str], Optional[str]]:
    s = str(token or "").strip().upper()
    m_pref = re.match(r"^([MW])\s+(\d+(?:\.\d+)?)$", s)
    if m_pref:
        return m_pref.group(1), normalize_size_us(m_pref.group(2))
    return None, normalize_size_us(s)


def match_target_sizes(
    available_sizes: Optional[Sequence[str]],
    gender: str,
    men_targets: Optional[Sequence[str]] = None,
    women_targets: Optional[Sequence[str]] = None,
) -> List[str]:
    """Cruza stock disponible contra tallas comerciales objetivo en Colombia."""
    if not available_sizes or gender == "kids":
        return []

    men_set = {x for x in (normalize_size_us(s) for s in (men_targets or DEFAULT_MEN_SIZES_US)) if x}
    women_set = {x for x in (normalize_size_us(s) for s in (women_targets or DEFAULT_WOMEN_SIZES_US)) if x}

    matched: List[str] = []
    seen = set()

    for tok in available_sizes:
        pref, norm = _parse_available_token(tok)
        if not norm:
            continue

        if gender == "men":
            if pref in (None, "M") and norm in men_set:
                lbl = us_to_co_label(norm, "men")
                if lbl not in seen:
                    seen.add(lbl)
                    matched.append(lbl)
        elif gender == "women":
            if pref in (None, "W") and norm in women_set:
                lbl = us_to_co_label(norm, "women")
                if lbl not in seen:
                    seen.add(lbl)
                    matched.append(lbl)
        else:
            # Unisex o dual: respetar prefijo si existe
            if pref == "M" and norm in men_set:
                lbl = f"Hombre {us_to_co_label(norm, 'men')}"
                if lbl not in seen:
                    seen.add(lbl)
                    matched.append(lbl)
            elif pref == "W" and norm in women_set:
                lbl = f"Mujer {us_to_co_label(norm, 'women')}"
                if lbl not in seen:
                    seen.add(lbl)
                    matched.append(lbl)
            elif pref is None:
                if norm in men_set:
                    lbl = f"Hombre {us_to_co_label(norm, 'men')}"
                    if lbl not in seen:
                        seen.add(lbl)
                        matched.append(lbl)
                if norm in women_set:
                    lbl = f"Mujer {us_to_co_label(norm, 'women')}"
                    if lbl not in seen:
                        seen.add(lbl)
                        matched.append(lbl)

    return matched
