import json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backend"))
from app.engine import Config, Item, evaluate, market_median, package_status, price_band

CASOS = json.load(open(os.path.join(ROOT, "fixtures", "casos.json"), encoding="utf-8"))["casos"]


class SharedCases(unittest.TestCase):
    def test_casos_compartidos(self):
        for c in CASOS:
            with self.subTest(c["nombre"]):
                i = c["item"]
                item = Item(
                    i["price_usd"], i["weight_lb"], i["trm"], i.get("sale_price_cop", 0),
                    i.get("comparables", 0), i.get("dims_in"), i.get("us_shipping_usd", 0.0),
                    i.get("official_price_cop"), i.get("discount_vs_official"),
                )
                ev = evaluate(item, Config(**c.get("config", {})))
                if "veredicto" in c:
                    self.assertEqual(ev.verdict, c["veredicto"])
                if "costo_usd" in c:
                    self.assertAlmostEqual(ev.landed_cost_usd, c["costo_usd"], places=2)
                if "peso_facturable" in c:
                    self.assertAlmostEqual(ev.billable_lb, c["peso_facturable"], places=2)


class EngineTests(unittest.TestCase):
    def test_fx_buffer_applied(self):
        ev = evaluate(Item(10, 1, 4000, 300000, 5))
        self.assertAlmostEqual(ev.trm_used, 4060)

    def test_scenarios_ordered(self):
        s = evaluate(Item(10, 1, 4000, 300000, 5)).scenarios
        self.assertLess(s[0].margin, s[1].margin)
        self.assertLess(s[1].margin, s[2].margin)

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            evaluate(Item(0, 1, 4000, 1, 5))
        with self.assertRaises(ValueError):
            evaluate(Item(10, 1, 4000, 0, 5))

    def test_anna_tx_and_packaging_and_seller_commission(self):
        cfg = Config(
            sales_tax_rate=0.0825,
            packaging_cost_cop=5000,
            seller_commission_pct=0.10,
            national_shipping_cop=0,
            use_marketplace_fees=False,
        )
        ev = evaluate(Item(50, 2, 4000, official_price_cop=800000, discount_vs_official=0.25, comparables=5, us_shipping_usd=7), cfg)
        # Anna TX = 50 + 50*0.0825 + 7 = 61.125 -> 61.12 (round-half-to-even)
        self.assertAlmostEqual(ev.anna_tx_cost_usd, 61.12, places=2)
        self.assertEqual(ev.packaging_cost_cop, 5000)
        self.assertEqual(ev.scenarios[1].sale_price_cop, 600000)
        # 10% seller commission on 600,000 = 60,000; no marketplace fees
        self.assertEqual(ev.scenarios[1].seller_commission_cop, 60000)
        self.assertEqual(ev.scenarios[1].net_revenue_cop, 540000)
        self.assertAlmostEqual(ev.discount_vs_official, 0.25, places=4)

    def test_fixed_seller_commission_and_marketplace_toggle(self):
        cfg_direct = Config(seller_commission_fixed_cop=25000, national_shipping_cop=0, use_marketplace_fees=False)
        ev_direct = evaluate(Item(20, 1, 4000, 300000, 5), cfg_direct)
        self.assertEqual(ev_direct.scenarios[1].seller_commission_cop, 25000)
        self.assertEqual(ev_direct.scenarios[1].net_revenue_cop, 275000)

        cfg_mkt = Config(seller_commission_fixed_cop=25000, national_shipping_cop=0, use_marketplace_fees=True)
        ev_mkt = evaluate(Item(20, 1, 4000, 300000, 5), cfg_mkt)
        # 20% marketplace fees on 300k = 60k less
        self.assertEqual(ev_mkt.scenarios[1].net_revenue_cop, 215000)

    def test_price_band_bounds(self):
        cfg = Config(packaging_cost_cop=5000, seller_commission_pct=0.10, national_shipping_cop=12000, min_profit_cop=120000)
        item = Item(45, 2, 4000, official_price_cop=850000, discount_vs_official=0.20, comparables=5, dims_in=[14, 10, 5])
        band = price_band(item, cfg)
        self.assertEqual(band["official_store_price_cop"], 850000)
        self.assertEqual(band["suggested_sale_price_cop"], 680000)
        self.assertLess(band["break_even_price_cop"], band["min_viable_price_cop"])
        self.assertLess(band["min_viable_price_cop"], band["official_store_price_cop"])
        self.assertGreater(band["max_discount_viable"], 0.20)

    def test_median_discards_outliers(self):
        self.assertEqual(market_median([100, 110, 120, 5, 900]), 110)
        self.assertIsNone(market_median([]))

    def test_package_warning(self):
        self.assertEqual(package_status([50, 50])["nivel"], "ok")
        self.assertEqual(package_status([80, 90])["nivel"], "cerca")
        self.assertEqual(package_status([120, 90])["nivel"], "excedido")


if __name__ == "__main__":
    unittest.main()
