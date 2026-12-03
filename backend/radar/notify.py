"""Alertas de tenis rentables 100% hacia Discord (webhook configurable) y opcional Telegram."""
from __future__ import annotations

import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, List, Optional

USER_AGENT = "RopaUSA-Radar/1.0"   # Discord rechaza el agente por defecto de urllib
COLORS = {"verde": 0x16A34A, "amarillo": 0xEAB308, "rojo": 0xDC2626}
ICONS = {"verde": "🟢", "amarillo": "🟡", "rojo": "🔴"}
_DISCORD_WEBHOOK_HOSTS = {"discord.com", "discordapp.com", "ptb.discord.com", "canary.discord.com"}
_DISCORD_WEBHOOK_PATH_RE = re.compile(r"^/api/webhooks/\d{15,25}/[A-Za-z0-9._-]{20,120}$")
HOW_TO_BUY = (
    "1) Abre el enlace y verifica tallas disponibles · "
    "2) Envía a bodega Anna, TX (75409) · "
    "3) Si compras, regístralo en Paquete / Anna TX con '+ Registrar compra online'"
)


def _cop(x: float) -> str:
    return "$" + f"{x:,.0f}".replace(",", ".")


def alert_fields(d, username: str = "Caza Ofertas Tenis") -> dict:
    """Construye los campos estructurados de la alerta con Anna, TX y Colombia separados."""
    o = d.offer
    ev = d.ev
    base = ev.scenarios[1]
    before = o.old_price_usd or (o.price_usd / (1 - d.discount))
    b = ev.breakdown_usd

    ship_txt = (
        "Envío EE. UU. GRATIS"
        if d.us_shipping_usd == 0
        else f"+ US${d.us_shipping_usd:.2f} envío EE. UU. (gratis ≥ US$50)"
    )
    anna_tx_line = (
        f"Producto US${b['precio']:.2f} + Tax TX US${b['sales_tax']:.2f} + "
        f"{ship_txt} = **US${ev.anna_tx_cost_usd:.2f}** ({_cop(ev.anna_tx_cost_cop)} COP)"
    )
    colombia_line = (
        f"Flete/Aduana US${ev.colombia_import_usd:.2f} + Embalaje {_cop(ev.packaging_cost_cop)} = "
        f"**US${ev.landed_cost_usd:.2f} ({_cop(ev.landed_cost_cop)} COP)**"
    )
    co_competition = (
        f"Tienda Oficial CO: {_cop(d.official_price_co_cop)} → "
        f"**Nuestro Precio: {_cop(d.our_sale_price_cop)}** (-{d.discount_vs_official_co:.0%} más barato)"
    )
    profit_line = (
        f"**{_cop(base.profit_cop)} COP libre** ({base.margin:.0%} ROI) · "
        f"Vendedor: {_cop(base.seller_commission_cop)} COP"
    )
    gender_label = {"men": "Hombre", "women": "Mujer", "unisex": "Unisex"}.get(getattr(d, "gender", "unisex"), "Adulto")
    sizes_list = getattr(d, "matching_sizes", None) or []
    sizes_line = f"{gender_label}: " + " · ".join(sizes_list) if sizes_list else f"{gender_label}: Verificar talla en la web"

    return {
        "username": username,
        "verdict": ev.verdict,
        "color": ev.color,
        "rentable_100": d.is_100_rentable,
        "title": o.title,
        "brand": d.brand,
        "gender": gender_label,
        "sizes": sizes_line,
        "sku": d.sku or "N/D",
        "url": o.link,
        "image": o.thumbnail,
        "store": o.store + (" (oficial)" if o.is_official else ""),
        "price": f"**US${o.price_usd:.2f}** (antes US${before:.2f} · **-{d.discount:.0%} OFF**)",
        "anna_tx": anna_tx_line,
        "colombia_cost": colombia_line,
        "co_competition": co_competition,
        "profit": profit_line,
        "real": " · ".join(d.signals) or "Descuento verificado vs precio oficial",
        "units": f"Hasta {d.max_units} par(es) por paquete de US$200",
        "how": HOW_TO_BUY,
        "market_source": d.market_source,
        "trm": f"TRM con colchón {ev.trm_used:,.0f}".replace(",", "."),
    }


def discord_payload(a: dict) -> dict:
    badge = "100% RENTABLE" if a.get("rentable_100") else a["verdict"]
    embed = {
        "title": f"{ICONS[a['color']]} {badge} · {a['title']}"[:256],
        "color": COLORS[a["color"]],
        "fields": [
            {"name": "🏷️ Modelo y Tienda", "value": f"{a['brand']} · {a['store']} · SKU: `{a['sku']}`", "inline": False},
            {"name": "👟 Tallas comerciales en stock", "value": a.get("sizes", "Adulto"), "inline": False},
            {"name": "💸 Oferta en EE. UU.", "value": a["price"], "inline": False},
            {"name": "📦 Puesto en casa Anna, TX (EE. UU.)", "value": a["anna_tx"], "inline": False},
            {"name": "✈️ Precio final puesto en casa (Colombia)", "value": a["colombia_cost"], "inline": False},
            {"name": "🇨🇴 Competencia en Colombia", "value": a["co_competition"], "inline": False},
            {"name": "💰 Ganancia libre + Vendedor", "value": a["profit"], "inline": False},
            {"name": "🔍 Señales de descuento", "value": a["real"], "inline": True},
            {"name": "📦 Cupo caja US$200", "value": a["units"], "inline": True},
            {"name": "🛒 Cómo comprar", "value": a["how"], "inline": False},
        ],
        "footer": {"text": f"{a['trm']} · Bodega Anna, TX 75409 · Ref CO: {a['market_source']}"},
    }
    if a["url"]:
        embed["url"] = a["url"]
    if a["image"]:
        embed["image"] = {"url": a["image"]}
    return {"username": a.get("username", "Caza Ofertas Tenis"), "embeds": [embed]}


def _strip_md(s: str) -> str:
    return s.replace("**", "")


def telegram_text(a: dict) -> str:
    e = html.escape
    lines = [
        f"{ICONS[a['color']]} <b>{e(a['verdict'])}</b> · {e(a['title'])} ({e(a['sku'])})",
        f"Tallas: {e(a.get('sizes', 'Adulto'))}",
        f"Oferta: {e(_strip_md(a['price']))}",
        f"Anna, TX: {e(_strip_md(a['anna_tx']))}",
        f"Final Colombia: {e(_strip_md(a['colombia_cost']))}",
        f"Venta CO: {e(_strip_md(a['co_competition']))}",
        f"Ganancia: {e(_strip_md(a['profit']))} · {e(a['units'])}",
    ]
    if a["url"]:
        lines.append(f'<a href="{e(a["url"], quote=True)}">Ver tenis en tienda oficial</a>')
    return "\n".join(lines)


def validate_discord_webhook_url(url: str) -> bool:
    """Valida que la URL pertenezca estrictamente a un webhook oficial de Discord (previene SSRF)."""
    try:
        parsed = urllib.parse.urlparse((url or "").strip())
    except ValueError:
        return False
    return (
        parsed.scheme == "https"
        and parsed.netloc.lower() in _DISCORD_WEBHOOK_HOSTS
        and bool(_DISCORD_WEBHOOK_PATH_RE.match(parsed.path))
        and not parsed.query
        and not parsed.fragment
    )


def _post(url: str, data: bytes, content_type: str) -> None:
    req = urllib.request.Request(url, data=data, headers={"Content-Type": content_type, "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30):
            pass
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="ignore")[:180]
        except Exception:
            pass
        raise RuntimeError(f"Discord HTTP {exc.code}: {body or exc.reason}") from exc


def send_test_message(webhook_url: Optional[str] = None, username: str = "Caza Ofertas Tenis") -> Dict[str, object]:
    """Envía un mensaje de prueba al webhook configurado sin exponer su URL."""
    hook = (webhook_url or os.environ.get("DISCORD_WEBHOOK_URL") or "").strip()
    if not hook:
        return {"ok": False, "message": "No hay DISCORD_WEBHOOK_URL configurado."}
    if not validate_discord_webhook_url(hook):
        return {
            "ok": False,
            "message": "El Webhook no es válido. Debe ser https://discord.com/api/webhooks/...",
        }
    payload = {
        "username": username,
        "embeds": [
            {
                "title": "✅ Conexión exitosa · Caza Ofertas Tenis",
                "description": (
                    "El bot de Discord quedó conectado correctamente.\n"
                    "Solo recibirás alertas de tenis Nike, Jordan y Adidas 100% rentables "
                    "hacia la bodega de **Anna, TX (75409)**."
                ),
                "color": COLORS["verde"],
                "footer": {"text": "Bodega Anna, TX 75409 · Solo ofertas 100% rentables"},
            }
        ],
    }
    try:
        _post(hook, json.dumps(payload).encode("utf-8"), "application/json")
        return {"ok": True, "message": "Mensaje de prueba enviado correctamente a Discord."}
    except Exception as exc:
        return {"ok": False, "message": f"Error enviando a Discord: {exc}"}


def channels() -> List[str]:
    out = []
    if os.environ.get("DISCORD_WEBHOOK_URL"):
        out.append("discord")
    if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"):
        out.append("telegram")
    return out


def send(a: dict, sleep_sec: float = 1.5) -> List[str]:
    sent = []
    hook = os.environ.get("DISCORD_WEBHOOK_URL")
    if hook:
        _post(hook, json.dumps(discord_payload(a)).encode(), "application/json")
        sent.append("discord")
        time.sleep(sleep_sec)
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if token and chat:
        method, data = (
            ("sendPhoto", {"photo": a["image"], "caption": telegram_text(a)})
            if a["image"]
            else ("sendMessage", {"text": telegram_text(a), "disable_web_page_preview": "true"})
        )
        data.update({"chat_id": chat, "parse_mode": "HTML"})
        _post(
            f"https://api.telegram.org/bot{token}/{method}",
            urllib.parse.urlencode(data).encode(),
            "application/x-www-form-urlencoded",
        )
        sent.append("telegram")
    return sent
