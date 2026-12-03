import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backend"))

try:
    from app.main import (
        OrderCreateIn,
        OrderStatusIn,
        RadarConfigUpdateIn,
        RadarPreviewIn,
        ScanCreateIn,
        ScanReviewIn,
        create_order_endpoint,
        create_scan_endpoint,
        current_package_endpoint,
        delete_order_endpoint,
        get_radar_config_endpoint,
        list_scans_endpoint,
        radar_preview_endpoint,
        review_scan_endpoint,
        serve_preview,
        ship_package_endpoint,
        update_order_status_endpoint,
        update_radar_config_endpoint,
    )
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False


@unittest.skipUnless(HAS_FASTAPI, "fastapi no instalado en el entorno")
class WorkflowEndToEndTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "workflow.db")
        self.cfg_path = os.path.join(self.tmp_dir, "radar_config.json")
        shutil.copyfile(os.path.join(ROOT, "fixtures", "radar_config.json"), self.cfg_path)
        self._old_db = os.environ.get("ROPA_DB_PATH")
        self._old_cfg = os.environ.get("ROPA_RADAR_CONFIG_PATH")
        os.environ["ROPA_DB_PATH"] = self.db_path
        os.environ["ROPA_RADAR_CONFIG_PATH"] = self.cfg_path

    def tearDown(self):
        if self._old_db is None:
            os.environ.pop("ROPA_DB_PATH", None)
        else:
            os.environ["ROPA_DB_PATH"] = self._old_db
        if self._old_cfg is None:
            os.environ.pop("ROPA_RADAR_CONFIG_PATH", None)
        else:
            os.environ["ROPA_RADAR_CONFIG_PATH"] = self._old_cfg
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_full_scan_review_package_and_radar_workflow(self):
        # 1. Vista HTML servida
        resp = serve_preview()
        self.assertTrue(os.path.exists(resp.path))

        # 2. Compradora escanea prenda en tienda física → entra a Bandeja de Aprobación
        created = create_scan_endpoint(
            ScanCreateIn(
                tienda="Burlington",
                marca="Fear of God Essentials",
                categoria="sudadera",
                modelo="Essentials Hoodie",
                talla="M",
                precio_usd=29.99,
                compare_at_usd=90.0,
                trm=3950.0,
            )
        )
        scan = created["scan"]
        self.assertEqual(scan["estado_aprobacion"], "pendiente")
        self.assertEqual(scan["precio_oficial_co_cop"], 449900)
        self.assertIsNotNone(created["price_band"])

        # 3. Escaneo de marca desconocida queda pendiente como PREGUNTAR
        unknown = create_scan_endpoint(
            ScanCreateIn(
                tienda="Marshalls",
                marca="Old Mill Co",
                categoria="sudadera",
                precio_usd=12.0,
                trm=3950.0,
            )
        )
        self.assertEqual(unknown["scan"]["veredicto"], "PREGUNTAR")
        self.assertEqual(unknown["scan"]["estado_aprobacion"], "pendiente")

        # 4. Admins listan pendientes y aprueban ajustando el descuento competitivo bajo tienda oficial CO
        pending = list_scans_endpoint(status="pendiente")["scans"]
        self.assertEqual(len(pending), 2)

        reviewed = review_scan_endpoint(
            scan["id"],
            ScanReviewIn(
                decision="COMPRAR",
                official_price_cop=460000,
                discount_vs_official=0.25,
                nota_equipo="Buena rotación en Medellín",
            ),
        )
        self.assertEqual(reviewed["scan"]["estado_aprobacion"], "aprobado")
        self.assertEqual(reviewed["scan"]["precio_venta_aprobado_cop"], 345000)
        self.assertEqual(reviewed["scan"]["comision_vendedor_cop"], 17250)

        # 5. Compradora marca "La compré" → suma al paquete Anna, TX
        o1 = create_order_endpoint(
            OrderCreateIn(
                origen="tienda",
                escaneo_id=scan["id"],
                tienda="Burlington",
                marca="Fear of God Essentials",
                modelo="Essentials Hoodie",
                categoria="sudadera",
                talla="M",
                precio_usd=29.99,
                precio_oficial_co_cop=460000,
                precio_venta_objetivo_cop=345000,
            )
        )
        self.assertEqual(o1["package_status"]["nivel"], "ok")

        # 6. Admins compran tenis visto en Bot Discord y lo registran manualmente (+ Registrar tenis)
        o2 = create_order_endpoint(
            OrderCreateIn(
                origen="online",
                oferta_url="https://www.nike.com/t/vaporfly-3-dv4129-102",
                sku="DV4129-102",
                tienda="nike.com",
                marca="Nike",
                modelo="Nike Vaporfly 3",
                categoria="tenis",
                precio_usd=135.0,
                envio_eeuu_usd=0.0,
                precio_oficial_co_cop=1249900,
                precio_venta_objetivo_cop=999920,
            )
        )
        # 29.99 + 135.0 = 164.99 >= 160 (80% de 200) → cerca del tope
        self.assertEqual(o2["package_status"]["nivel"], "cerca")

        pkg_now = current_package_endpoint()
        self.assertEqual(len(pkg_now["orders"]), 2)
        self.assertAlmostEqual(pkg_now["package_status"]["total_usd"], 164.99, places=2)

        # 7. Actualizar estado de un pedido y probar borrado de uno temporal
        upd = update_order_status_endpoint(
            o2["order"]["id"], OrderStatusIn(estado="en_casillero")
        )
        self.assertEqual(upd["order"]["estado"], "en_casillero")

        temp_order = create_order_endpoint(
            OrderCreateIn(
                origen="online",
                tienda="adidas.com",
                marca="Adidas",
                modelo="Test",
                categoria="tenis",
                precio_usd=40.0,
            )
        )
        self.assertTrue(delete_order_endpoint(temp_order["order"]["id"])["ok"])

        # 8. Despachar caja de Anna, TX a Colombia → abre nueva caja vacía
        shipped = ship_package_endpoint()
        self.assertEqual(shipped["shipped_package"]["estado"], "enviado")
        self.assertEqual(shipped["next_open_package"]["estado"], "abierto")
        after_ship = current_package_endpoint()
        self.assertEqual(len(after_ship["orders"]), 0)
        self.assertEqual(after_ship["package_status"]["total_usd"], 0.0)

        # 9. Configuración en caliente del Bot Discord + Preview
        updated_cfg = update_radar_config_endpoint(
            RadarConfigUpdateIn(min_profit_cop=150000, min_discount_pct=0.40)
        )
        self.assertEqual(updated_cfg["filtros"]["min_profit_cop"], 150000)
        loaded_cfg = get_radar_config_endpoint()
        self.assertEqual(loaded_cfg["filtros"]["min_discount_pct"], 0.40)

        preview = radar_preview_endpoint(RadarPreviewIn(trm=3950.0, live=False, live_market=False))
        self.assertEqual(preview["min_profit_cop"], 150000)
        self.assertGreaterEqual(len(preview["rentables"]), 3)
        self.assertIn("discord_embed", preview["rentables"][0])


if __name__ == "__main__":
    unittest.main()
