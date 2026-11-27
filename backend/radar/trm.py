"""TRM oficial del día (Superfinanciera vía datos.gov.co, sin clave)."""
import json
import urllib.request

URL = "https://www.datos.gov.co/resource/32sa-8pi3.json?$limit=1&$order=vigenciadesde%20DESC"


def today(timeout: int = 20) -> float:
    with urllib.request.urlopen(URL, timeout=timeout) as r:
        rows = json.load(r)
    value = float(rows[0]["valor"])
    if not 1000 < value < 10000:
        raise ValueError(f"TRM fuera de rango: {value}")
    return value
