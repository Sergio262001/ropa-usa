"""Catálogo de referencia Colombia (fixtures/catalogo_co.json) y detección de marca/categoría/modelo."""
import json
import os
from typing import Optional, Tuple

_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "catalogo_co.json")

# Palabras (en minúscula) que delatan la categoría en un título en inglés.
CATEGORY_WORDS = [
    ("tenis", ["shoe", "sneaker", "trainer", "runner", "running", "basketball", "air force", "air max", "dunk",
               "samba", "gazelle", "spezial", "superstar", "ultraboost", "campus", "cortez", "pegasus", "vomero",
               "vaporfly", "metcon", "blazer", "killshot", "court vision", "revolution", "forum", "stan smith",
               "adizero", "supernova", "duramo", "grand court", "jordan 1", "jordan 3", "jordan 4", "jordan 11",
               "spizike", "max aura", "slide", "cleat"]),
    ("sudadera", ["hoodie", "sweatshirt", "fleece", "crew neck", "crewneck"]),
    ("chaqueta", ["jacket", "windbreaker", "parka", "puffer", "anorak"]),
    ("pantaloneta", ["shorts", "short "]),
    ("jean", ["jeans", "denim"]),
    ("pantalon", ["pants", "joggers", "jogger", "tights", "leggings", "trousers"]),
    ("polo", ["polo"]),
    ("camiseta", ["t-shirt", "tee", "tank", "top", "jersey", "shirt"]),
]


def load(path: str = _PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def detect_category(title: str) -> Optional[str]:
    t = title.lower() + " "
    for cat, words in CATEGORY_WORDS:
        if any(w in t for w in words):
            return cat
    return None


def detect_brand(title: str, cat: dict) -> Optional[str]:
    t = title.lower()
    t_compact = t.replace(" ", "")
    # Jordan antes que Nike: "Nike Air Jordan" vale como Jordan.
    for b in sorted(cat["precios"], key=lambda b: (b != "Jordan", -len(b))):
        bl = b.lower()
        if bl in t or bl.replace(" ", "") in t_compact:
            return b
    for alias, real in cat.get("alias", {}).items():
        al = alias.lower()
        if al in t or al.replace(" ", "") in t_compact:
            return real
    return None


def detect_official_model_price(cat: dict, brand: str, title: str) -> Optional[Tuple[str, float]]:
    """Busca si el título corresponde a un modelo oficial conocido en Colombia."""
    models = cat.get("modelos_oficiales_co", {}).get(brand, {})
    if not models or not title:
        return None
    t = title.lower()
    for model_key in sorted(models.keys(), key=len, reverse=True):
        if model_key in t:
            return model_key, float(models[model_key])
    return None


def reference(cat: dict, brand: str, category: str, title: str = "") -> Optional[Tuple[float, int, float, Optional[list]]]:
    """(precio_cop, n, peso_lb, caja_in) o None si no hay referencia."""
    c = cat.get("categorias", {}).get(category)
    if not c:
        return None
    model_match = detect_official_model_price(cat, brand, title) if title else None
    price = model_match[1] if model_match else cat["precios"].get(brand, {}).get(category)
    if not price:
        return None
    return float(price), cat.get("n_por_defecto", 3), c["peso_lb"], c.get("caja_in")
