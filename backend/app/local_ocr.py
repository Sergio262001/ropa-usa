"""Motor OCR local (100% offline) con rapidocr-onnxruntime para etiquetas y prendas Ross.

Si `rapidocr_onnxruntime` no está instalado en un entorno concreto (ej. CI sin deps),
devuelve listas vacías sin romper el resto del backend.
"""
from __future__ import annotations

import base64
import binascii
import io
import re
from typing import List, Optional, Tuple

try:
    import cv2  # type: ignore
    import numpy as np  # type: ignore
    from PIL import Image, ImageOps  # type: ignore
    from rapidocr_onnxruntime import RapidOCR  # type: ignore
    _HAS_OCR = True
except Exception:
    _HAS_OCR = False

_OCR_ENGINE: Optional[object] = None
_DATA_URL_RE = re.compile(r"^data:image/[a-zA-Z0-9+.-]+;base64,(.+)$", re.DOTALL)


def is_available() -> bool:
    return _HAS_OCR


def _get_ocr_engine():
    global _OCR_ENGINE
    if not _HAS_OCR:
        return None
    if _OCR_ENGINE is None:
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _decode_and_normalize(raw_bytes: bytes):
    """Decodifica imagen respetando orientación EXIF y limita lado máximo a 1600px."""
    img = Image.open(io.BytesIO(raw_bytes))
    img = ImageOps.exif_transpose(img).convert("RGB")
    max_side = 1600
    w, h = img.size
    if max(w, h) > max_side:
        scale = max_side / float(max(w, h))
        img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
    arr = np.array(img)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def _group_boxes_into_lines(ocr_result: list, min_conf: float = 0.45) -> List[str]:
    """Ordena cajas OCR de arriba a abajo y agrupa fragmentos en la misma línea horizontal."""
    items: List[Tuple[float, float, float, str]] = []
    for entry in ocr_result or []:
        if not isinstance(entry, (list, tuple)) or len(entry) < 3:
            continue
        box, text, conf = entry[0], str(entry[1] or "").strip(), float(entry[2] or 0.0)
        if not text or conf < min_conf:
            continue
        ys = [float(pt[1]) for pt in box]
        xs = [float(pt[0]) for pt in box]
        y_center = sum(ys) / len(ys)
        height = max(8.0, max(ys) - min(ys))
        x_left = min(xs)
        items.append((y_center, x_left, height, text))

    if not items:
        return []

    items.sort(key=lambda r: (r[0], r[1]))
    lines: List[List[Tuple[float, float, float, str]]] = []
    for item in items:
        y_c, _, h, _ = item
        if lines:
            prev_row = lines[-1]
            prev_y = sum(r[0] for r in prev_row) / len(prev_row)
            prev_h = sum(r[2] for r in prev_row) / len(prev_row)
            tol = max(10.0, 0.55 * max(h, prev_h))
            if abs(y_c - prev_y) <= tol:
                prev_row.append(item)
                continue
        lines.append([item])

    merged_lines: List[str] = []
    for row in lines:
        row.sort(key=lambda r: r[1])
        merged = " ".join(r[3] for r in row).strip()
        if merged:
            merged_lines.append(merged)
    return merged_lines


def extract_text_from_image_bytes(raw_bytes: bytes, min_conf: float = 0.45) -> List[str]:
    """Extrae líneas de texto ordenadas desde los bytes de una foto real."""
    if not raw_bytes or not _HAS_OCR:
        return []
    try:
        engine = _get_ocr_engine()
        if engine is None:
            return []
        bgr = _decode_and_normalize(raw_bytes)
        result, _ = engine(bgr)
        return _group_boxes_into_lines(result or [], min_conf=min_conf)
    except Exception:
        return []


def extract_text_from_base64(b64_or_data_url: str, min_conf: float = 0.45) -> List[str]:
    """Decodifica base64 / data URL y extrae líneas OCR locales."""
    raw = (b64_or_data_url or "").strip()
    if not raw:
        return []
    m = _DATA_URL_RE.match(raw)
    if m:
        raw = m.group(1)
    try:
        raw_bytes = base64.b64decode(re.sub(r"\s+", "", raw), validate=False)
    except (binascii.Error, ValueError):
        return []
    return extract_text_from_image_bytes(raw_bytes, min_conf=min_conf)
