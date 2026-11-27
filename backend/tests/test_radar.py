import json, os, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backend"))
from app import catalog
from radar import google_shopping as gs
from radar.evaluate import assess
from radar import notify
from radar.store import Store, DAY

CAT = catalog.load()
TRM = 3462
OFFERS = {o.key: o for o in gs.parse(json.load(open(os.path.join(ROOT, "fixtures", "serpapi_ejemplo.json"))))}


class RadarTests(unittest.TestCase):
    def test_parse_skips_invalid(self):
        self.assertEqual(len(OFFERS), 7)
        self.assertEqual(OFFERS["a1"].old_price_usd, 115.0)
        self.assertIsNone(OFFERS["a7"].old_price_usd)

    def test_category_and_brand(self):
        self.assertEqual(catalog.detect_category("Nike Air Force 1 '07 Men's Shoes"), "tenis")
        self.assertEqual(catalog.detect_category("adidas Essentials Fleece Hoodie"), "sudadera")
        self.assertEqual(catalog.detect_brand("Air Jordan 1 Low Men's Shoes", CAT), "Jordan")
        self.assertEqual(catalog.detect_brand("adidas Tiro 24 Pants", CAT), "Adidas")

    def test_verdicts(self):
        v = {k: (assess(o, CAT, TRM) or None) for k, o in OFFERS.items()}
        self.assertEqual(v["a1"].ev.verdict, "COMPRAR")      # Jordan en nike.com, envío gratis (>US$50)
        self.assertEqual(v["a2"].ev.verdict, "PENSARLO")     # paga US$7 de envío por ser < US$50
        self.assertEqual(v["a3"].ev.verdict, "NO COMPRAR")   # la caja paga flete por volumen
        self.assertEqual(v["a4"].ev.verdict, "NO COMPRAR")
        self.assertIsNone(v["a5"])                           # solo 37 % de descuento
        self.assertIsNone(v["a6"])                           # Puma no está en el radar
        self.assertIsNone(v["a7"])                           # sin precio anterior ni historial

    def test_us_shipping_rules(self):
        self.assertEqual(assess(OFFERS["a1"], CAT, TRM).us_shipping_usd, 0)    # nike.com ≥ US$50
        self.assertEqual(assess(OFFERS["a2"], CAT, TRM).us_shipping_usd, 7)    # adidas.com < US$50
        self.assertEqual(assess(OFFERS["a4"], CAT, TRM).us_shipping_usd, 8)    # otra tienda

    def test_units_per_package(self):
        self.assertEqual(assess(OFFERS["a1"], CAT, TRM).max_units, 3)          # 3 × 55 × 1.07 < 200

    def test_real_discount_signals(self):
        d = assess(OFFERS["a1"], CAT, TRM, avg_30d=100, low_30d=60)
        self.assertIn("Precio original de la marca US$115", d.signals)
        self.assertIn("Precio más bajo en 30 días", d.signals)
        self.assertIn("45% bajo su promedio de 30 días", d.signals)
        d = assess(OFFERS["a1"], CAT, TRM, low_30d=45)
        self.assertIn("Este mes estuvo más barato (US$45)", d.signals)

    def test_run_skips_resellers_by_default(self):
        import io, contextlib
        from radar import run
        db = os.path.join(tempfile.mkdtemp(), "r.db")
        fixture = os.path.join(ROOT, "fixtures", "serpapi_ejemplo.json")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            run.main(["--from-file", fixture, "--dry-run", "--trm", str(TRM), "--include-yellow", "--db", db])
        self.assertIn("Air Jordan", out.getvalue())
        self.assertNotIn("Macy", out.getvalue())

    def test_tenis_dependen_de_aduana(self):
        from app.engine import Config
        d = assess(OFFERS["a1"], CAT, 4100, cfg=Config(customs_mode="exento"))
        self.assertEqual(d.ev.verdict, "COMPRAR")

    def test_history_enables_discount(self):
        d = assess(OFFERS["a7"], CAT, 4100, avg_30d=130.0)
        self.assertIsNotNone(d)
        self.assertAlmostEqual(d.discount, 1 - 70 / 130)

    def test_official_store_flag(self):
        self.assertEqual(OFFERS["a1"].official, "nike")
        self.assertEqual(OFFERS["a2"].official, "adidas")
        self.assertFalse(OFFERS["a4"].is_official)    # Macy's

    def test_discord_and_telegram_messages(self):
        a = notify.alert_fields(assess(OFFERS["a1"], CAT, TRM))
        d = notify.discord_payload(a)["embeds"][0]
        self.assertTrue(d["title"].startswith("🟢 COMPRAR"))
        self.assertEqual(d["color"], 0x16A34A)
        self.assertEqual(d["url"], "https://www.nike.com/t/air-jordan-1-low")
        f = {x["name"]: x["value"] for x in d["fields"]}
        self.assertIn("(oficial)", f["Tienda"])
        self.assertIn("-52%", f["Precio"])
        self.assertIn("envío gratis", f["Precio"])
        self.assertIn("US$115", f["¿Descuento real?"])
        self.assertIn("Hasta 3", f["Cantidad"])
        self.assertIn("casillero", f["Cómo comprar"])
        t = notify.telegram_text(a)
        self.assertIn("<b>COMPRAR</b>", t)
        self.assertNotIn("<script", notify.telegram_text({**a, "title": "<script>"}))

    def test_no_channels_without_env(self):
        import os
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


if __name__ == "__main__":
    unittest.main()
