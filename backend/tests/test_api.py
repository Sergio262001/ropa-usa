import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backend"))

try:
    from fastapi import HTTPException
    from app.main import (
        EvaluateIn,
        PackageIn,
        evaluate_endpoint,
        health,
        market_price_endpoint,
        package_endpoint,
    )
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False


@unittest.skipUnless(HAS_FASTAPI, "fastapi no instalado en el entorno")
class ApiTests(unittest.TestCase):
    def test_health_anna_tx(self):
        res = health()
        self.assertTrue(res["ok"])
        self.assertIn("Anna, TX", res["bodega"])

    def test_market_price_lookup_offline_model(self):
        body = market_price_endpoint(brand="Nike", title="Nike Vaporfly 3", live=False)
        self.assertEqual(body["official_price_cop"], 1249900)
        self.assertEqual(body["suggested_sale_cop"], round(1249900 * 0.80))

    def test_market_price_missing_raises_404(self):
        with self.assertRaises(HTTPException) as ctx:
            market_price_endpoint(brand="MarcaInexistente", title="Modelo X", live=False)
        self.assertEqual(ctx.exception.status_code, 404)

    def test_evaluate_with_auto_colombia_price_and_band(self):
        body = EvaluateIn(
            price_usd=95.0,
            weight_lb=2.0,
            dims_in=[14, 10, 5],
            trm=3950.0,
            brand="Nike",
            model_title="Nike Vaporfly 3",
            discount_vs_official=0.20,
            live_market=False,
        )
        data = evaluate_endpoint(body)
        self.assertEqual(data["evaluation"]["verdict"], "COMPRAR")
        self.assertEqual(data["price_band"]["official_store_price_cop"], 1249900)
        self.assertEqual(data["price_band"]["suggested_sale_price_cop"], 999920)
        self.assertGreater(data["evaluation"]["scenarios"][1]["seller_commission_cop"], 0)
        self.assertAlmostEqual(data["evaluation"]["anna_tx_cost_usd"], 102.84, places=2)

    def test_package_status_endpoint(self):
        res = package_endpoint(PackageIn(item_prices_usd=[120.0, 50.0]))
        self.assertEqual(res["nivel"], "cerca")


if __name__ == "__main__":
    unittest.main()
