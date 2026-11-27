"""Alertas a Discord (webhook) y/o Telegram (bot), según las variables de entorno presentes.

DISCORD_WEBHOOK_URL                      → canal de ofertas online (Ajustes del canal › Integraciones › Webhooks)
TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID    → opcional
"""
import html
import json
import os
import time
import urllib.parse
import urllib.request
from typing import List

USER_AGENT = "RopaUSA-Radar/0.4"   # Discord rechaza el agente por defecto de urllib
COLORS = {"verde": 0x16A34A, "amarillo": 0xEAB308, "rojo": 0xDC2626}
ICONS = {"verde": "🟢", "amarillo": "🟡", "rojo": "🔴"}
HOW_TO_BUY = ("1) Abre el enlace y revisa tallas (Google no las muestra) · "
              "2) Envía a la dirección del casillero · 3) Regístralo en Casillero de la app")


def _cop(x: float) -> str:
    return "$" + f"{x:,.0f}".replace(",", ".")


def alert_fields(d) -> dict:
    """Datos de la alerta, independientes del canal."""
    o, b = d.offer, d.ev.scenarios[1]
    before = o.price_usd / (1 - d.discount)
    ship = "envío gratis" if d.us_shipping_usd == 0 else \
        f"+ US${d.us_shipping_usd:.0f} envío (gratis si el pedido suma US$50: júntala con otras)"
    return {
        "verdict": d.ev.verdict, "color": d.ev.color, "title": o.title, "url": o.link, "image": o.thumbnail,
        "store": o.store + (" (oficial)" if o.is_official else ""),
        "price": f"US${o.price_usd:.2f} (antes US${before:.2f}, -{d.discount:.0%}) · {ship}",
        "real": " · ".join(d.signals) or "Sin historial todavía",
        "profit": f"{_cop(b.profit_cop)} COP ({b.margin:.0%}) por unidad",
        "cost": f"{_cop(d.ev.landed_cost_cop)} COP",
        "ref": f"{d.category} {d.brand}: {_cop(d.ref_price_cop)}",
        "units": f"Hasta {d.max_units} por paquete de US$200",
        "how": HOW_TO_BUY,
        "trm": f"TRM con colchón {d.ev.trm_used:,.0f}".replace(",", "."),
    }


def discord_payload(a: dict) -> dict:
    embed = {
        "title": f"{ICONS[a['color']]} {a['verdict']} · {a['title']}"[:256],
        "color": COLORS[a["color"]],
        "fields": [
            {"name": "Precio", "value": a["price"], "inline": False},
            {"name": "¿Descuento real?", "value": a["real"], "inline": False},
            {"name": "Tienda", "value": a["store"], "inline": True},
            {"name": "Ganancia estimada", "value": a["profit"], "inline": True},
            {"name": "Costo puesto", "value": a["cost"], "inline": True},
            {"name": "Ref. Colombia", "value": a["ref"], "inline": True},
            {"name": "Cantidad", "value": a["units"], "inline": True},
            {"name": "Cómo comprar", "value": a["how"], "inline": False},
        ],
        "footer": {"text": a["trm"] + " · valores fiscales provisionales"},
    }
    if a["url"]:
        embed["url"] = a["url"]
    if a["image"]:
        embed["thumbnail"] = {"url": a["image"]}
    return {"username": "Caza Ofertas", "embeds": [embed]}


def telegram_text(a: dict) -> str:
    e = html.escape
    lines = [f"{ICONS[a['color']]} <b>{a['verdict']}</b> · {e(a['title'])}",
             f"{a['price']}",
             f"{e(a['store'])} · {e(a['real'])}",
             f"Ganancia estimada {a['profit']} · {a['units']}",
             f"Costo puesto {a['cost']} · Ref. Colombia {e(a['ref'])}"]
    if a["url"]:
        lines.append(f'<a href="{e(a["url"], quote=True)}">Ver oferta</a>')
    return "\n".join(lines)


def _post(url: str, data: bytes, content_type: str) -> None:
    req = urllib.request.Request(url, data=data, headers={"Content-Type": content_type, "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30):
        pass


def channels() -> List[str]:
    out = []
    if os.environ.get("DISCORD_WEBHOOK_URL"):
        out.append("discord")
    if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"):
        out.append("telegram")
    return out


def send(a: dict) -> List[str]:
    sent = []
    hook = os.environ.get("DISCORD_WEBHOOK_URL")
    if hook:
        _post(hook, json.dumps(discord_payload(a)).encode(), "application/json")
        sent.append("discord")
        time.sleep(1.2)  # límite de Discord: ~30 mensajes/min por webhook
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if token and chat:
        method, data = ("sendPhoto", {"photo": a["image"], "caption": telegram_text(a)}) if a["image"] \
            else ("sendMessage", {"text": telegram_text(a), "disable_web_page_preview": "true"})
        data.update({"chat_id": chat, "parse_mode": "HTML"})
        _post(f"https://api.telegram.org/bot{token}/{method}", urllib.parse.urlencode(data).encode(),
              "application/x-www-form-urlencoded")
        sent.append("telegram")
    return sent
