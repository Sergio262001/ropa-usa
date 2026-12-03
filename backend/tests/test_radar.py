import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backend"))

from app import catalog, colombia_market
from app.engine import Config
from radar import google_shopping as gs
from radar import notify, official_scrapers, run, sizes
from radar.evaluate import assess, config_from_radar, load_radar_config
from radar.store import DAY, Store

try:
    from fastapi import HTTPException
    from app.main import (
        DiscordWebhookIn,
        RadarConfigUpdateIn,
        RadarRunIn,
        clear_radar_alerts_endpoint,
        discord_status_endpoint,
        radar_run_endpoint,
        save_discord_webhook_endpoint,
        update_radar_config_endpoint,
    )
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False

CAT = catalog.load()
RADAR_CFG = load_radar_config()
TRM = 3950.0
SERP_OFFERS = {o.key: o for o in gs.parse(json.load(open(os.path.join(ROOT, "fixtures", "serpapi_ejemplo.json"), encoding="utf-8")))}
SNEAKER_OFFERS = {o.key: o for o in gs.parse(json.load(open(os.path.join(ROOT, "fixtures", "ofertas_tenis_ejemplo.json"), encoding="utf-8")))}


class ColombiaMarketTests(unittest.TestCase):
    def test_live_mco_prioritizes_official_store_and_caches(self):
        calls = []

        def fake_mco(query: str) -> dict:
            calls.append(query)
            return {
                "results": [
                    {"title": "Tenis Nike Vaporfly 3", "price": 1249900, "currency_id": "COP", "official_store_id": 101, "official_store_name": "Nike Colombia"},
                    {"title": "Tenis Nike Vaporfly 3 Running", "price": 1299900, "currency_id": "COP", "official_store_id": 101, "official_store_name": "Nike"},
                    {"title": "Replica Vaporfly barata", "price": 180000, "currency_id": "COP"},
                    {"title": "Tenis Nike Vaporfly usado", "price": 500000, "currency_id": "COP"},
                ]
            }

        db = os.path.join(tempfile.mkdtemp(), "mkt.db")
        res1 = colombia_market.lookup_colombia_price(
            "Nike", "Nike Vaporfly 3 Men's Shoes", sku="DV4129-102", cat=CAT, db_path=db, discount_vs_official=0.20, live=True, fetcher=fake_mco
        )
        self.assertEqual(res1["source"], "mercadolibre_oficial_co")
        self.assertEqual(res1["official_price_cop"], 1274900)
        self.assertEqual(res1["suggested_sale_cop"], round(1274900 * 0.80))
        self.assertFalse(res1["cached"])
        self.assertEqual(len(calls), 1)

        # Segunda llamada usa la caché de 24h sin consultar de nuevo
        res2 = colombia_market.lookup_colombia_price(
            "Nike", "Nike Vaporfly 3 Men's Shoes", sku="DV4129-102", cat=CAT, db_path=db, discount_vs_official=0.25, live=True, fetcher=fake_mco
        )
        self.assertTrue(res2["cached"])
        self.assertEqual(res2["suggested_sale_cop"], round(1274900 * 0.75))
        self.assertEqual(len(calls), 1)

    def test_catalog_model_fallback(self):
        res = colombia_market.lookup_colombia_price("Adidas", "adidas Ultraboost Light Running Shoes", cat=CAT, live=False)
        self.assertEqual(res["official_price_cop"], 899900)
        self.assertIn("catalogo_modelo:ultraboost", res["source"])


class OfficialScrapersTests(unittest.TestCase):
    def test_parse_nike_and_adidas_payloads(self):
        nike_payload = {
            "data": {
                "products": {
                    "products": [
                        {
                            "title": "Nike Vaporfly 3",
                            "subtitle": "Men's Road Racing Shoes",
                            "url": "{countryLang}/t/vaporfly-3/DV4129-102",
                            "price": {"currentPrice": 95.0, "fullPrice": 260.0},
                            "images": {"squarishURL": "https://static.nike.com/v3.png"},
                            "colorways": [{"pid": "DV4129-102", "pdpUrl": "{countryLang}/t/vaporfly-3/DV4129-102"}],
                        }
                    ]
                }
            }
        }
        adidas_payload = {
            "raw": {
                "itemList": {
                    "items": [
                        {
                            "displayName": "Ultraboost Light Running Shoes",
                            "productId": "JH6789",
                            "salePrice": 54.0,
                            "price": 190.0,
                            "link": "/us/ultraboost-light/JH6789.html",
                            "image": {"src": "https://assets.adidas.com/ub.jpg"},
                        }
                    ]
                }
            }
        }
        cfg = {**RADAR_CFG, "scraper": {"request_delay_sec": 0, "timeout_sec": 5, "max_pages_per_store": 1}}
        offers = official_scrapers.scrape_official_sneakers(
            cfg,
            nike_fetcher=lambda _url: nike_payload,
            adidas_fetcher=lambda _url: adidas_payload,
        )
        self.assertEqual(len(offers), 2)
        self.assertEqual(offers[0].official, "nike")
        self.assertEqual(offers[0].sku, "DV4129-102")
        self.assertEqual(offers[0].link, "https://www.nike.com/t/vaporfly-3/DV4129-102")
        self.assertEqual(offers[1].official, "adidas")
        self.assertEqual(offers[1].sku, "JH6789")
        self.assertEqual(offers[1].link, "https://www.adidas.com/us/ultraboost-light/JH6789.html")

    def test_parse_json_ld_fallback(self):
        html_doc = """
        <html><head>
        <script type="application/ld+json">
        {
          "@context": "https://schema.org",
          "@type": "ItemList",
          "itemListElement": [
            {
              "@type": "ListItem",
              "item": {
                "@type": "Product",
                "name": "Nike Air Max 90",
                "sku": "CN8490-100",
                "url": "https://www.nike.com/t/air-max-90/CN8490-100",
                "image": ["https://static.nike.com/am90.png"],
                "offers": {"@type": "Offer", "price": "65.00", "highPrice": "130.00"}
              }
            }
          ]
        }
        </script>
        <script type="application/ld+json">{ invalid json</script>
        </head></html>
        """
        parsed = official_scrapers.parse_json_ld_offers(html_doc, "nike", "nike.com")
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].sku, "CN8490-100")
        self.assertEqual(parsed[0].price_usd, 65.0)
        self.assertEqual(parsed[0].old_price_usd, 130.0)
        self.assertEqual(parsed[0].thumbnail, "https://static.nike.com/am90.png")

    def test_parse_nike_next_data_html_and_shopify_products(self):
        next_payload = {
            "props": {
                "pageProps": {
                    "initialState": {
                        "Wall": {
                            "productGroupings": [
                                {
                                    "products": [
                                        {
                                            "productCode": "HQ2593-004",
                                            "productType": "FOOTWEAR",
                                            "copy": {"title": "Nike Pegasus Premium", "subTitle": "Running Shoes"},
                                            "prices": {"currentPrice": 110.0, "initialPrice": 220.0},
                                            "colorwayImages": {"squarishURL": "https://static.nike.com/peg.png"},
                                            "pdpUrl": {"url": "https://www.nike.com/t/pegasus/HQ2593-004"},
                                        },
                                        {
                                            "productCode": "APP-111",
                                            "productType": "APPAREL",
                                            "copy": {"title": "Nike Sportswear Tee"},
                                            "prices": {"currentPrice": 15.0, "initialPrice": 35.0},
                                        },
                                    ]
                                }
                            ]
                        }
                    }
                }
            }
        }
        html_doc = f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(next_payload)}</script></html>'
        nike_offers = official_scrapers.parse_nike_next_data_html(html_doc)
        self.assertEqual(len(nike_offers), 1)
        self.assertEqual(nike_offers[0].sku, "HQ2593-004")
        self.assertEqual(nike_offers[0].price_usd, 110.0)
        self.assertEqual(nike_offers[0].old_price_usd, 220.0)
        self.assertEqual(nike_offers[0].thumbnail, "https://static.nike.com/peg.png")

        dtlr_payload = {
            "products": [
                {
                    "id": 1,
                    "title": "Ultraboost Light Running Shoes",
                    "vendor": "Adidas",
                    "product_type": "Footwear",
                    "handle": "adidas-ultraboost-light",
                    "images": [{"src": "https://cdn.dtlr.com/ub.jpg"}],
                    "variants": [{"sku": "JH6789", "price": "59.98", "compare_at_price": "190.00", "available": True}],
                },
                {
                    "id": 2,
                    "title": "Nike Sportswear T-Shirt",
                    "vendor": "Nike",
                    "product_type": "Apparel",
                    "handle": "nike-tee",
                    "variants": [{"sku": "TEE-1", "price": "15.00", "compare_at_price": "35.00"}],
                },
            ]
        }
        dtlr_offers = official_scrapers.parse_shopify_products_payload(dtlr_payload, store_domain="dtlr.com", official_key="dtlr")
        self.assertEqual(len(dtlr_offers), 1)
        self.assertEqual(dtlr_offers[0].store, "dtlr.com")
        self.assertEqual(dtlr_offers[0].official, "dtlr")
        self.assertEqual(dtlr_offers[0].price_usd, 59.98)

    def test_scrape_with_report_handles_source_failures(self):
        cfg = {**RADAR_CFG, "scraper": {"request_delay_sec": 0, "timeout_sec": 5, "max_pages_per_store": 1}}

        def broken_nike(_url):
            raise RuntimeError("timeout")

        adidas_ok = {"raw": {"itemList": {"items": [{"displayName": "Ultraboost", "productId": "JH6789", "salePrice": 55, "price": 190, "link": "/us/ub/JH6789.html"}]}}}
        offers, reports = official_scrapers.scrape_official_sneakers_with_report(
            cfg, nike_fetcher=broken_nike, adidas_fetcher=lambda _u: adidas_ok
        )
        self.assertEqual(len(offers), 1)
        self.assertFalse(reports[0]["ok"])
        self.assertTrue(reports[1]["ok"])


class RadarTests(unittest.TestCase):
    def test_parse_skips_invalid(self):
        self.assertEqual(len(SERP_OFFERS), 7)
        self.assertEqual(SERP_OFFERS["a1"].old_price_usd, 115.0)
        self.assertIsNone(SERP_OFFERS["a7"].old_price_usd)

    def test_category_and_brand(self):
        self.assertEqual(catalog.detect_category("Nike Air Force 1 '07 Men's Shoes"), "tenis")
        self.assertEqual(catalog.detect_category("adidas Essentials Fleece Hoodie"), "sudadera")
        self.assertEqual(catalog.detect_brand("Air Jordan 1 Low Men's Shoes", CAT), "Jordan")
        self.assertEqual(catalog.detect_brand("adidas Tiro 24 Pants", CAT), "Adidas")

    def test_100_rentable_filter_on_sneakers(self):
        v = {k: assess(o, CAT, TRM, radar_cfg=RADAR_CFG) for k, o in SNEAKER_OFFERS.items()}
        self.assertTrue(v["nike:DV4129-102"].is_100_rentable)
        self.assertGreaterEqual(v["nike:DV4129-102"].ev.scenarios[1].profit_cop, 50000)
        self.assertTrue(v["adidas:JH6789"].is_100_rentable)
        self.assertTrue(v["nike:604133-050"].is_100_rentable)
        # Con aduana exenta (≤ US$200) y comisión 5%, Air Jordan 1 Low ($55) ya supera $50k libres
        self.assertTrue(v["nike:553558-161"].is_100_rentable)
        # No alcanzan rentabilidad o $50k libres
        self.assertFalse(v["adidas:IF1234"].is_100_rentable)
        self.assertIsNotNone(v["nike:CW2288-111"])
        self.assertFalse(v["nike:CW2288-111"].is_100_rentable)
        # Oferta con < 20% de descuento se descarta de entrada
        low_disc = gs.Offer(
            key="nike:LOW15", title="Nike Air Force 1 '07 Men's Shoes",
            price_usd=85.0, old_price_usd=100.0, store="nike.com",
            link="https://www.nike.com/t/af1", thumbnail=None, official="nike",
            sku="CW2288-111", category="tenis", gender="men", available_sizes_us=["8.5"],
        )
        self.assertIsNone(assess(low_disc, CAT, TRM, radar_cfg=RADAR_CFG))
        # Sandalias / Slides se excluyen cuando excluir_sandalias=True
        slide_offer = gs.Offer(
            key="nike:SLIDE1", title="Nike Calm 2.0 Women's Marbled Slides",
            price_usd=28.97, old_price_usd=60.0, store="nike.com",
            link="https://www.nike.com/t/calm-slides", thumbnail=None, official="nike",
            sku="II7271-102", category="tenis", gender="women", available_sizes_us=["6.5"],
        )
        self.assertIsNone(assess(slide_offer, CAT, TRM, radar_cfg=RADAR_CFG))

    def test_us_shipping_and_anna_tx_rules(self):
        d = assess(SNEAKER_OFFERS["nike:DV4129-102"], CAT, TRM, radar_cfg=RADAR_CFG)
        self.assertEqual(d.us_shipping_usd, 0.0)
        # 95 * (1 + 0.0825) = 102.8375
        self.assertAlmostEqual(d.ev.anna_tx_cost_usd, 102.84, places=2)
        d_low = assess(SNEAKER_OFFERS["adidas:IF1234"], CAT, TRM, radar_cfg=RADAR_CFG)
        self.assertEqual(d_low.us_shipping_usd, 7.0)
        self.assertAlmostEqual(d_low.ev.anna_tx_cost_usd, 38.0 * 1.0825 + 7.0, places=2)

    def test_units_per_package(self):
        d = assess(SNEAKER_OFFERS["adidas:JH6789"], CAT, TRM, radar_cfg=RADAR_CFG)
        # 3 * 54 * 1.0825 = 175.365 < 200
        self.assertEqual(d.max_units, 3)

    def test_run_filters_only_100_rentable_sneakers(self):
        db = os.path.join(tempfile.mkdtemp(), "r.db")
        fixture = os.path.join(ROOT, "fixtures", "ofertas_tenis_ejemplo.json")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            run.main(["--from-file", fixture, "--dry-run", "--trm", str(TRM), "--db", db])
        txt = out.getvalue()
        self.assertIn("Vaporfly 3", txt)
        self.assertIn("Ultraboost Light", txt)
        self.assertIn("Air Max Plus", txt)
        self.assertIn("Air Jordan 1 Low", txt)
        self.assertNotIn("Duramo SL", txt)
        self.assertNotIn("Air Force 1", txt)

    def test_discord_and_telegram_messages(self):
        d = assess(SNEAKER_OFFERS["nike:DV4129-102"], CAT, TRM, radar_cfg=RADAR_CFG)
        a = notify.alert_fields(d)
        emb = notify.discord_payload(a)["embeds"][0]
        self.assertIn("100% RENTABLE", emb["title"])
        self.assertEqual(emb["color"], 0x16A34A)
        self.assertEqual(emb["url"], "https://www.nike.com/t/vaporfly-3-road-racing-shoes-dv4129-102")
        self.assertEqual(emb["image"]["url"], "https://static.nike.com/a/images/t_PDP_864_v1/f_auto,b_rgb:f5f5f5/vaporfly-3.png")
        f = {x["name"]: x["value"] for x in emb["fields"]}
        self.assertIn("DV4129-102", f["🏷️ Modelo y Tienda"])
        self.assertIn("-63% OFF", f["💸 Oferta en EE. UU."])
        self.assertIn("US$102.84", f["📦 Puesto en casa Anna, TX (EE. UU.)"])
        self.assertIn("Embalaje", f["✈️ Precio final puesto en casa (Colombia)"])
        self.assertIn("Tienda Oficial CO", f["🇨🇴 Competencia en Colombia"])
        self.assertIn("Vendedor", f["💰 Ganancia libre + Vendedor"])
        t = notify.telegram_text(a)
        self.assertIn("<b>COMPRAR</b>", t)
        self.assertNotIn("**", t)
        self.assertNotIn("<script", notify.telegram_text({**a, "title": "<script>"}))

    def test_no_channels_without_env(self):
        for k in ("DISCORD_WEBHOOK_URL", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
            os.environ.pop(k, None)
        self.assertEqual(notify.channels(), [])

    def test_store_dedupe_and_average(self):
        s = Store(os.path.join(tempfile.mkdtemp(), "t.db"))
        now = 1_000_000_000
        for i, p in enumerate([100, 110, 120]):
            s.record("x", p, now - (i + 1) * DAY)
        self.assertEqual(s.avg_30d("x", now), 110)
        self.assertTrue(s.should_alert("x", 50, now))
        s.mark_alerted("x", 50, now)
        self.assertFalse(s.should_alert("x", 49, now + 60))
        self.assertTrue(s.should_alert("x", 47, now + 60))
        self.assertTrue(s.should_alert("x", 50, now + 8 * DAY))

    def test_validate_discord_webhook_url_ssrf_guard(self):
        self.assertTrue(notify.validate_discord_webhook_url("https://discord.com/api/webhooks/123456789012345678/AbCdEfGhIjKlMnOpQrStUvWxYz123456"))
        self.assertFalse(notify.validate_discord_webhook_url("http://discord.com/api/webhooks/123456789012345678/AbCdEfGhIjKlMnOpQrStUvWxYz123456"))
        self.assertFalse(notify.validate_discord_webhook_url("https://evil.example.com/api/webhooks/123456789012345678/AbCdEfGhIjKlMnOpQrStUvWxYz123456"))
        self.assertFalse(notify.validate_discord_webhook_url("https://discord.com/api/webhooks/short/bad"))

    def test_kids_exclusion_and_strict_colombia_commercial_sizes(self):
        # 1. Cero niños: Baby/Toddler, Big Kids, GS, PS, Youth descartados en seco
        for kids_title in (
            "Jordan 23/7.2 EasyOn Baby/Toddler Shoes",
            "Nike Air Max 90 Big Kids' Shoes",
            "Air Jordan 1 Retro High OG (GS)",
            "Nike Dunk Low PS Youth Shoes",
        ):
            o_kids = gs.Offer(
                key=f"nike:{kids_title[:6]}",
                title=kids_title,
                price_usd=32.97,
                old_price_usd=75.0,
                store="nike.com",
                link="https://www.nike.com/t/x/1",
                thumbnail=None,
                official="nike",
                sku="HF3414-602",
                category="tenis",
                available_sizes_us=["6.5", "7", "8.5"],
            )
            self.assertIsNone(assess(o_kids, CAT, TRM, radar_cfg=RADAR_CFG))

        # 2. Hombre CO 40 (US 8.5/9) y Mujer CO 36 (US 6.5/7), incluyendo tallas duales
        matched_w = sizes.match_target_sizes(["W 7 / M 5.5", "W 9 / M 7.5"], "women", ["8.5", "9"], ["6.5", "7"])
        self.assertEqual(matched_w, ["US 7 (CO 36.5)"])
        # Una talla dual W 7 / M 5.5 NO sirve para Hombre CO 40 (M 8.5/9)
        self.assertEqual(sizes.match_target_sizes(["W 7 / M 5.5"], "men", ["8.5", "9"], ["6.5", "7"]), [])

        # 3. Rechazo estricto cuando solo hay tallas grandes o no hay stock
        no_stock_offer = gs.Offer(
            key="nike:BIG-1",
            title="Nike Vaporfly 3 Men's Road Racing Shoes",
            price_usd=95.0,
            old_price_usd=260.0,
            store="nike.com",
            link="https://www.nike.com/t/vaporfly-3/DV4129-102",
            thumbnail=None,
            official="nike",
            sku="DV4129-102",
            category="tenis",
            gender="men",
            available_sizes_us=["12", "13"],
        )
        deal_no_sz = assess(no_stock_offer, CAT, TRM, radar_cfg=RADAR_CFG)
        self.assertIsNotNone(deal_no_sz)
        self.assertFalse(deal_no_sz.is_100_rentable)
        self.assertIn("Sin stock en tallas objetivo", deal_no_sz.size_check_reason or "")

        # Sin tallas reportadas tampoco alerta en modo estricto
        none_sz_offer = gs.Offer(
            key="nike:NONE-1",
            title="Nike Vaporfly 3 Men's Road Racing Shoes",
            price_usd=95.0,
            old_price_usd=260.0,
            store="nike.com",
            link="https://www.nike.com/t/vaporfly-3/DV4129-102",
            thumbnail=None,
            official="nike",
            sku="DV4129-102",
            category="tenis",
            gender="men",
            available_sizes_us=None,
        )
        self.assertFalse(assess(none_sz_offer, CAT, TRM, radar_cfg=RADAR_CFG).is_100_rentable)

    def test_fetch_nike_live_stock_matches_available_gtins_and_embed_shows_sizes(self):
        pdp_next = {
            "props": {
                "pageProps": {
                    "selectedProduct": {
                        "genders": ["WOMEN"],
                        "sizes": [
                            {"label": "6.5", "localizedLabel": "W 6.5 / M 5", "gtins": [{"gtin": "00111"}]},
                            {"label": "7", "localizedLabel": "W 7 / M 5.5", "gtins": [{"gtin": "00222"}]},
                            {"label": "9", "localizedLabel": "W 9 / M 7.5", "gtins": [{"gtin": "00333"}]},
                        ],
                    }
                }
            }
        }
        pdp_html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(pdp_next)}</script>'
        gtins_json = {
            "objects": [
                {"gtin": "00111", "available": True, "level": "HIGH"},
                {"gtin": "00222", "available": False, "level": "OOS"},
                {"gtin": "00333", "available": True, "level": "LOW"},
            ]
        }
        offer = gs.Offer(
            key="nike:DV4129-600",
            title="Nike Vaporfly 3 Road Racing Shoes",
            price_usd=95.0,
            old_price_usd=260.0,
            store="nike.com",
            link="https://www.nike.com/t/vaporfly-3/DV4129-600",
            thumbnail="https://static.nike.com/v3.png",
            official="nike",
            sku="DV4129-600",
            category="tenis",
        )
        gender, avail = official_scrapers.fetch_nike_live_stock(
            offer, html_fetcher=lambda _u: pdp_html, gtins_fetcher=lambda _u: gtins_json
        )
        self.assertEqual(gender, "women")
        self.assertIn("W 6.5", avail)
        self.assertNotIn("W 7", avail)

        deal = assess(
            offer,
            CAT,
            TRM,
            radar_cfg=RADAR_CFG,
            check_live_stock=True,
            stock_fetcher=lambda o: official_scrapers.fetch_nike_live_stock(
                o, html_fetcher=lambda _u: pdp_html, gtins_fetcher=lambda _u: gtins_json
            ),
        )
        self.assertTrue(deal.is_100_rentable)
        self.assertEqual(deal.matching_sizes, ["US 6.5 (CO 36)"])
        emb = notify.discord_payload(notify.alert_fields(deal))["embeds"][0]
        f = {x["name"]: x["value"] for x in emb["fields"]}
        self.assertIn("US 6.5 (CO 36)", f["👟 Tallas comerciales en stock"])

    def test_parse_6pm_initial_state_and_live_stock_for_adidas(self):
        listing_state = {
            "products": {
                "list": [
                    {
                        "productType": "Shoes",
                        "brandName": "adidas",
                        "productName": "Ultraboost Light Running Shoes",
                        "price": "$59.99",
                        "originalPrice": "$190.00",
                        "txAttrFacet_Gender": ["Women"],
                        "styleId": "JH6789",
                        "msaImageId": "71abc123",
                        "productUrl": "/p/adidas-ultraboost-light/product/9982016/color/12309",
                    },
                    {
                        "productType": "Shoes",
                        "brandName": "adidas",
                        "productName": "Grand Court Big Kids Shoes",
                        "price": "$29.99",
                        "originalPrice": "$55.00",
                        "txAttrFacet_Gender": ["Kids"],
                        "styleId": "KID01",
                        "productUrl": "/p/kid/product/1/color/2",
                    },
                ]
            }
        }
        list_html = f'<script>window.__INITIAL_STATE__ = {json.dumps(listing_state)};</script>'
        parsed = official_scrapers.parse_6pm_initial_state_html(list_html, default_gender="women")
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].official, "6pm")
        self.assertEqual(parsed[0].store, "6pm.com")
        self.assertEqual(parsed[0].gender, "women")
        self.assertEqual(parsed[0].price_usd, 59.99)
        self.assertIn("m.media-amazon.com/images/I/71abc123", parsed[0].thumbnail)

        pdp_state = {
            "product": {
                "detail": {
                    "genders": ["Women"],
                    "sizing": {
                        "dimensionIdToName": {"d3": "size", "d4": "width"},
                        "allValues": [
                            {"id": "2825", "value": "6"},
                            {"id": "2826", "value": "6.5"},
                            {"id": "2827", "value": "7"},
                        ],
                        "stockData": [
                            {"color": "12309", "onHand": "0", "d3": "2825"},
                            {"color": "12309", "onHand": "4", "d3": "2826"},
                            {"color": "99999", "onHand": "5", "d3": "2827"},
                        ],
                    },
                }
            }
        }
        pdp_html = f'<script>window.__INITIAL_STATE__ = {json.dumps(pdp_state)};</script>'
        gender, avail = official_scrapers.fetch_6pm_live_stock(parsed[0], html_fetcher=lambda _u: pdp_html)
        self.assertEqual(gender, "women")
        self.assertEqual(avail, ["W 6.5"])

        deal = assess(
            parsed[0],
            CAT,
            TRM,
            radar_cfg=RADAR_CFG,
            check_live_stock=True,
            stock_fetcher=lambda o: official_scrapers.fetch_6pm_live_stock(o, html_fetcher=lambda _u: pdp_html),
        )
        self.assertTrue(deal.is_100_rentable)
        self.assertEqual(deal.matching_sizes, ["US 6.5 (CO 36)"])


@unittest.skipUnless(HAS_FASTAPI, "fastapi no instalado en el entorno")
class DiscordEndpointsTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.env_path = os.path.join(self.tmp_dir, ".env")
        self.radar_db = os.path.join(self.tmp_dir, "radar.db")
        self.cfg_path = os.path.join(self.tmp_dir, "radar_config.json")
        shutil.copyfile(os.path.join(ROOT, "fixtures", "radar_config.json"), self.cfg_path)
        with open(self.env_path, "w", encoding="utf-8") as f:
            f.write("")
        self._old_env = os.environ.get("ROPA_ENV_PATH")
        self._old_rdb = os.environ.get("ROPA_RADAR_DB_PATH")
        self._old_cfg = os.environ.get("ROPA_RADAR_CONFIG_PATH")
        self._old_hook = os.environ.get("DISCORD_WEBHOOK_URL")
        os.environ["ROPA_ENV_PATH"] = self.env_path
        os.environ["ROPA_RADAR_DB_PATH"] = self.radar_db
        os.environ["ROPA_RADAR_CONFIG_PATH"] = self.cfg_path
        os.environ.pop("DISCORD_WEBHOOK_URL", None)

    def tearDown(self):
        for k, old in (
            ("ROPA_ENV_PATH", self._old_env),
            ("ROPA_RADAR_DB_PATH", self._old_rdb),
            ("ROPA_RADAR_CONFIG_PATH", self._old_cfg),
            ("DISCORD_WEBHOOK_URL", self._old_hook),
        ):
            if old is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = old
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_webhook_persistence_dry_run_and_clear_alerts(self):
        st0 = discord_status_endpoint()
        self.assertFalse(st0["discord_configured"])

        with self.assertRaises(HTTPException) as bad:
            save_discord_webhook_endpoint(DiscordWebhookIn(webhook_url="https://evil.example.com/api/webhooks/123456789012345678/AbCdEfGhIjKlMnOpQrStUvWxYz123456"))
        self.assertEqual(bad.exception.status_code, 422)

        valid_hook = "https://discord.com/api/webhooks/123456789012345678/AbCdEfGhIjKlMnOpQrStUvWxYz123456"
        saved = save_discord_webhook_endpoint(DiscordWebhookIn(webhook_url=valid_hook))
        self.assertTrue(saved["ok"])
        self.assertTrue(saved["discord_configured"])
        st1 = discord_status_endpoint()
        self.assertTrue(st1["discord_configured"])
        self.assertNotIn("AbCdEf", str(st1))

        # Actualizar tallas comerciales por endpoint
        rc_upd = update_radar_config_endpoint(
            RadarConfigUpdateIn(tallas_hombre_us=["8.5", "9.5"], tallas_mujer_us=["6.5", "7.5"], solo_adultos=True)
        )
        self.assertEqual(rc_upd["filtros"]["tallas_hombre_us"], ["8.5", "9.5"])
        self.assertEqual(rc_upd["filtros"]["tallas_mujer_us"], ["6.5", "7.5"])

        # Dry run sobre fixture local (no hace llamadas HTTP reales)
        dry = radar_run_endpoint(RadarRunIn(trm=3950.0, live=False, live_market=False, dry_run=True))
        self.assertTrue(dry["ok"])
        self.assertTrue(dry["dry_run"])
        self.assertGreaterEqual(dry["profitable_count"], 3)
        self.assertTrue(all(len(it["matching_sizes"]) >= 1 for it in dry["sent_alerts"]))

        # Limpiar historial funciona aunque esté vacío o con filas
        Store(self.radar_db).mark_alerted("nike:DV4129-102", 95.0)
        self.assertEqual(len(discord_status_endpoint()["recent_alerts"]), 1)
        cleared = clear_radar_alerts_endpoint()
        self.assertEqual(cleared["cleared"], 1)
        self.assertEqual(discord_status_endpoint()["recent_alerts"], [])


if __name__ == "__main__":
    unittest.main()
