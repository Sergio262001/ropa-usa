"""Negocio 2 · Caza ofertas: nike.com / adidas.com con descuento real → Discord y/o Telegram.

Uso:
  python3 -m radar.run --from-file ../fixtures/serpapi_ejemplo.json --dry-run      # sin internet ni claves
  SERPAPI_KEY=... DISCORD_WEBHOOK_URL=... python3 -m radar.run                      # real (TRM automática)
Cada búsqueda consume 1 crédito de SerpApi; programar cada 6 h (ver .github/workflows/radar.yml).
"""
import argparse
import json
import sys
import time

from app import catalog
from app.engine import Config, CUSTOMS_EXEMPT
from radar import google_shopping as gs
from radar import notify, trm as trm_api
from radar.evaluate import assess
from radar.store import Store


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--trm", type=float, help="TRM manual (por defecto: la oficial del día)")
    p.add_argument("--queries", nargs="*", default=gs.DEFAULT_QUERIES)
    p.add_argument("--from-file", help="JSON de SerpApi guardado, en vez de llamar a la API")
    p.add_argument("--dry-run", action="store_true", help="imprimir en vez de enviar")
    p.add_argument("--include-yellow", action="store_true", help="también alertar PENSARLO")
    p.add_argument("--incluir-otras-tiendas", action="store_true",
                   help="además de nike.com/adidas.com, revendedores (Macy's, Foot Locker…)")
    p.add_argument("--aduana-exenta", action="store_true", help="solo si un agente aduanero lo confirmó")
    p.add_argument("--db", default="radar.db")
    a = p.parse_args(argv)

    if a.trm:
        trm = a.trm
    elif a.from_file:
        trm = 3460.0
    else:
        trm = trm_api.today()
    cfg = Config(customs_mode=CUSTOMS_EXEMPT) if a.aduana_exenta else Config()

    if not a.dry_run and not notify.channels():
        print("Falta DISCORD_WEBHOOK_URL o TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID (o usa --dry-run)", file=sys.stderr)
        return 2
    cat = catalog.load()
    store = Store(a.db)
    if a.from_file:
        payloads = [json.load(open(a.from_file, encoding="utf-8"))]
    else:
        key = gs.api_key_from_env()
        if not key:
            print("Falta SERPAPI_KEY", file=sys.stderr)
            return 2
        payloads = []
        for q in a.queries:          # secuencial y pausado
            payloads.append(gs.fetch(q, key))
            time.sleep(2)

    wanted = {"COMPRAR", "PENSARLO"} if a.include_yellow else {"COMPRAR"}
    sent = seen = 0
    for payload in payloads:
        for offer in gs.parse(payload):
            seen += 1
            if not offer.is_official and not a.incluir_otras_tiendas:
                continue
            avg, low, n = store.history_30d(offer.key)
            store.record(offer.key, offer.price_usd)
            deal = assess(offer, cat, trm, avg if n >= 3 else None, cfg, low_30d=low)
            if not deal or deal.ev.verdict not in wanted or not store.should_alert(offer.key, offer.price_usd):
                continue
            alert = notify.alert_fields(deal)
            if a.dry_run:
                print(notify.telegram_text(alert), "\n")
            else:
                notify.send(alert)
            store.mark_alerted(offer.key, offer.price_usd)
            sent += 1
    print(f"TRM {trm:,.2f} · {seen} ofertas revisadas · {sent} alerta(s).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
