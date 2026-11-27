import json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backend"))
from app.engine import Config, Item, evaluate, market_median, package_status

CASOS = json.load(open(os.path.join(ROOT, "fixtures", "casos.json")))["casos"]


class SharedCases(unittest.TestCase):
    def test_casos_compartidos(self):
        for c in CASOS:
            with self.subTest(c["nombre"]):
                i = c["item"]
                item = Item(i["price_usd"], i["weight_lb"], i["trm"], i["sale_price_cop"],
                            i.get("comparables", 0), i.get("dims_in"), i.get("us_shipping_usd", 0.0))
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

    def test_median_discards_outliers(self):
        self.assertEqual(market_median([100, 110, 120, 5, 900]), 110)
        self.assertIsNone(market_median([]))

    def test_package_warning(self):
        self.assertEqual(package_status([50, 50])["nivel"], "ok")
        self.assertEqual(package_status([80, 90])["nivel"], "cerca")
        self.assertEqual(package_status([120, 90])["nivel"], "excedido")


if __name__ == "__main__":
    unittest.main()
