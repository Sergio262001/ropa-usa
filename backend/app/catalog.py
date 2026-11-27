"""Catálogo de referencia Colombia (fixtures/catalogo_co.json) y detección de categoría."""
import json
import os
from typing import Optional, Tuple

_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "catalogo_co.json")

# Palabras (en minúscula) que delatan la categoría en un título en inglés.
CATEGORY_WORDS = [
    ("tenis", ["shoe", "sneaker", "trainer", "runner", "running", "air force", "air max", "dunk", "samba",
               "gazelle", "superstar", "ultraboost", "campus", "cortez", "pegasus", "jordan 1", "slide"]),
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
    # Jordan antes que Nike: "Nike Air Jordan" vale como Jordan.
    for b in sorted(cat["precios"], key=lambda b: (b != "Jordan", -len(b))):
        if b.lower() in t:
            return b
    return None


def reference(cat: dict, brand: str, category: str) -> Optional[Tuple[float, int, float, Optional[list]]]:
    """(precio_cop, n, peso_lb, caja_in) o None si no hay referencia."""
    price = cat["precios"].get(brand, {}).get(category)
    if not price:
        return None
    c = cat["categorias"][category]
    return price, cat.get("n_por_defecto", 3), c["peso_lb"], c.get("caja_in")
