"""Negocio 2 · Caza Ofertas de Tenis (Nike/Jordan/Adidas oficiales) → Bot de Discord configurable.

Uso:
  python3 -m radar.run --from-file ../fixtures/ofertas_tenis_ejemplo.json --dry-run
  DISCORD_WEBHOOK_URL=... python3 -m radar.run
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import List, Optional

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_ENV_PATH = os.path.join(_ROOT_DIR, ".env")

from app import catalog
from app.engine import CUSTOMS_EXEMPT
from radar import google_shopping as gs
from radar import notify, official_scrapers, trm as trm_api
from radar.evaluate import assess, config_from_radar, load_radar_config
from radar.store import Store


def _load_env_if_present() -> None:
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(_ENV_PATH, override=False)
    except Exception:
        pass


def main(argv: Optional[List[str]] = None) -> int:
    _load_env_if_present()
    p = argparse.ArgumentParser()
    p.add_argument("--config", help="Ruta a radar_config.json")
    p.add_argument("--trm", type=float, help="TRM manual (por defecto: la oficial del día)")
    p.add_argument("--from-file", help="JSON local de ofertas (en vez de scrapear en vivo)")
    p.add_argument("--use-serpapi", action="store_true", help="Usar SerpApi en vez del scraper sano gratuito")
    p.add_argument("--queries", nargs="*", default=gs.DEFAULT_QUERIES)
    p.add_argument("--dry-run", action="store_true", help="Imprimir alertas en consola sin enviar a Discord")
    p.add_argument("--include-yellow", action="store_true", help="Incluir veredicto PENSARLO además de 100% rentables")
    p.add_argument("--live-co", action="store_true", help="Consultar MercadoLibre Colombia en vivo")
    p.add_argument("--min-profit-cop", type=float, help="Sobrescribir ganancia mínima libre en COP")
    p.add_argument("--min-discount", type=float, help="Sobrescribir descuento mínimo en EE. UU. (0.35 = 35%)")
    p.add_argument("--aduana-exenta", action="store_true", help="Solo si un agente aduanero lo confirmó")
    p.add_argument("--db", default="radar.db")
    a = p.parse_args(argv)

    radar_cfg = load_radar_config(a.config) if a.config else load_radar_config()
    cfg = config_from_radar(radar_cfg)
    if a.aduana_exenta:
        cfg.customs_mode = CUSTOMS_EXEMPT
    if a.min_profit_cop is not None:
        cfg.min_profit_cop = a.min_profit_cop

    if a.trm:
        trm = a.trm
    elif a.from_file:
        trm = 3950.0
    else:
        trm = trm_api.today()

    if not a.dry_run and not notify.channels():
        print("Falta DISCORD_WEBHOOK_URL (o usa --dry-run)", file=sys.stderr)
        return 2

    cat = catalog.load()
    store = Store(a.db)

    offers = []
    if a.from_file:
        with open(a.from_file, encoding="utf-8") as f:
            offers = gs.parse(json.load(f))
    elif a.use_serpapi:
        key = gs.api_key_from_env()
        if not key:
            print("Falta SERPAPI_KEY", file=sys.stderr)
            return 2
        for q in a.queries:
            offers.extend(gs.parse(gs.fetch(q, key)))
            time.sleep(2)
    else:
        offers, reports = official_scrapers.scrape_official_sneakers_with_report(radar_cfg)
        for rep in reports:
            mark = "✓" if rep.get("ok") else "✗"
            err = f" ({rep['error']})" if rep.get("error") else ""
            print(f"[scraper] {mark} {rep['source']}: {rep['offers_found']} tenis{err}", file=sys.stderr)

    discord_cfg = radar_cfg.get("discord", {})
    bot_name = str(discord_cfg.get("username", "Caza Ofertas Tenis"))
    max_alerts = int(discord_cfg.get("max_alertas_por_corrida", 15))
    sleep_sec = float(discord_cfg.get("rate_limit_sleep_sec", 1.5))
    live_co = bool(a.live_co or (not a.from_file and radar_cfg.get("scraper", {}).get("consultar_precio_colombia_en_vivo", False)))
    include_yellow = bool(a.include_yellow or radar_cfg.get("filtros", {}).get("incluir_amarillos", False))
    only_official = bool(radar_cfg.get("filtros", {}).get("solo_tiendas_oficiales", True))

    sent = seen = 0
    for offer in offers:
        seen += 1
        if only_official and not offer.is_official:
            continue
        avg, low, n = store.history_30d(offer.key)
        store.record(offer.key, offer.price_usd)
        deal = assess(
            offer=offer,
            cat=cat,
            trm=trm,
            avg_30d=avg if n >= 3 else None,
            cfg=cfg,
            min_discount=a.min_discount,
            low_30d=low,
            radar_cfg=radar_cfg,
            db_path=a.db,
            live_market=live_co,
            check_live_stock=not bool(a.from_file),
        )
        if not deal:
            continue
        passes = deal.is_100_rentable or (include_yellow and deal.ev.verdict in {"COMPRAR", "PENSARLO"})
        if not passes or not store.should_alert(offer.key, offer.price_usd):
            continue

        alert = notify.alert_fields(deal, username=bot_name)
        if a.dry_run:
            print(notify.telegram_text(alert), "\n")
        else:
            notify.send(alert, sleep_sec=sleep_sec)
        store.mark_alerted(offer.key, offer.price_usd)
        sent += 1
        if sent >= max_alerts:
            break

    print(f"TRM {trm:,.2f} · {seen} tenis revisados · {sent} alerta(s) rentables.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
