import base64
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backend"))

from app import local_ocr, ross_tag, vision_analyzer

try:
    from fastapi import HTTPException
    from app.main import (
        GeminiKeyIn,
        ScanAnalyzeIn,
        ScanCreateIn,
        ScanPriceUpdateIn,
        ScanReviewIn,
        analyze_scan_endpoint,
        create_scan_endpoint,
        list_scans_endpoint,
        review_scan_endpoint,
        save_gemini_key_endpoint,
        serve_upload,
        update_scan_price_endpoint,
        vision_status_endpoint,
    )
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False

_TINY_PNG_B64 = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII="
)


def _file_to_data_url(path: str) -> str:
    with open(path, "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode("ascii")


class RossTagParserTests(unittest.TestCase):
    def test_isolates_ross_400_barcode_and_keeps_manufacturer_upc(self):
        parsed = ross_tag.parse_ross_tag(
            [
                "ROSS DRESS FOR LESS",
                "D1052C412",
                "COMPARE AT",
                "$180.00",
                "$79.99",
                "REDUCED",
                "$59.00",
                "400258143902",
                "0 12345 67890 5",
                "SIZE 10",
            ],
            garment_lines=[
                "GREAT BUYS $69.99",  # cartel de fondo de Foto 2 NO debe contaminar el precio Ross
                "NIKE AIR MAX PLUS",
                "CW2288-111",
            ],
        )
        self.assertEqual(parsed["ross_price_usd"], 59.0)
        self.assertEqual(parsed["regular_ross_price_usd"], 79.99)
        self.assertEqual(parsed["compare_at_usd"], 180.0)
        self.assertTrue(parsed["is_clearance"])
        self.assertEqual(parsed["ross_internal_code"], "400258143902")
        self.assertEqual(parsed["manufacturer_upc"], "012345678905")
        self.assertEqual(parsed["style_code"], "CW2288-111")
        self.assertEqual(parsed["brand"], "Nike")
        self.assertEqual(parsed["category"], "tenis")
        self.assertEqual(parsed["size"], "10")
        self.assertEqual(parsed["department"], "D1052")
        self.assertNotIn("400258143902", parsed["search_query"] or "")

    def test_compact_brand_and_barcode_argument_400(self):
        parsed = ross_tag.parse_ross_tag(
            ["MENS DENIM", "SIZE 32X30", "COMPARE AT $69.50", "$19.99"],
            barcode="400991122334",
            garment_lines=["CALVINKLEINJEANS"],
        )
        self.assertEqual(parsed["ross_internal_code"], "400991122334")
        self.assertIsNone(parsed["manufacturer_upc"])
        self.assertEqual(parsed["brand"], "Calvin Klein")
        self.assertEqual(parsed["category"], "jean")


@unittest.skipUnless(local_ocr.is_available(), "rapidocr-onnxruntime no disponible")
class RealRossPhotoOcrTests(unittest.TestCase):
    def test_reads_all_3_ross_test_photo_pairs(self):
        base = os.path.join(ROOT, "fixtures", "pruebas_ross")

        # Juego 1: Nike Air Max Plus con rebaja roja
        r1 = vision_analyzer.analyze_ross_item(
            tag_image_b64=_file_to_data_url(os.path.join(base, "1_etiqueta_ross_nike_rebaja.jpg")),
            garment_image_b64=_file_to_data_url(os.path.join(base, "1_tenis_nike_air_max_plus.jpg")),
            api_key="",
        )["extracted"]
        self.assertEqual(r1["ross_price_usd"], 59.0)
        self.assertEqual(r1["compare_at_usd"], 180.0)
        self.assertTrue(r1["is_clearance"])
        self.assertEqual(r1["size"], "10")
        self.assertEqual(r1["ross_internal_code"], "400258143902")

        # Juego 2: Adidas Ultraboost
        r2 = vision_analyzer.analyze_ross_item(
            tag_image_b64=_file_to_data_url(os.path.join(base, "2_etiqueta_ross_adidas_ultraboost.jpg")),
            garment_image_b64=_file_to_data_url(os.path.join(base, "2_tenis_adidas_ultraboost.jpg")),
            api_key="",
        )["extracted"]
        self.assertEqual(r2["ross_price_usd"], 54.99)
        self.assertEqual(r2["compare_at_usd"], 190.0)
        self.assertEqual(r2["size"], "9.5")
        self.assertEqual(r2["ross_internal_code"], "400812345678")

        # Juego 3: Jean Calvin Klein
        r3 = vision_analyzer.analyze_ross_item(
            tag_image_b64=_file_to_data_url(os.path.join(base, "3_etiqueta_ross_ck_jean.jpg")),
            garment_image_b64=_file_to_data_url(os.path.join(base, "3_jean_calvin_klein.jpg")),
            api_key="",
        )["extracted"]
        self.assertEqual(r3["ross_price_usd"], 19.99)
        self.assertEqual(r3["compare_at_usd"], 69.50)
        self.assertEqual(r3["size"], "32X30")
        self.assertEqual(r3["brand"], "Calvin Klein")
        self.assertEqual(r3["category"], "jean")
        self.assertEqual(r3["ross_internal_code"], "400991122334")


class VisionAnalyzerTests(unittest.TestCase):
    def test_hybrid_with_mocked_gemini_top3_candidates_and_citations(self):
        def fake_gemini(images, prompt, api_key):
            self.assertEqual(len(images), 2)
            self.assertIn("400258143902", prompt)
            return (
                {
                    "ross_price_usd": 59.0,
                    "compare_at_usd": 180.0,
                    "is_clearance": True,
                    "ross_internal_code": "400258143902",
                    "manufacturer_upc": "400258143902",  # blindado contra 400...
                    "style_code": "604133-050",
                    "brand": "Nike",
                    "exact_model": "Air Max Plus",
                    "category": "tenis",
                    "size": "10",
                    "search_query_co": "Nike Air Max Plus 604133-050",
                    "needs_model_confirmation": False,
                    "confidence": 0.92,
                    "candidates": [
                        {
                            "brand": "Nike",
                            "exact_model": "Air Max Plus",
                            "style_code": "604133-050",
                            "category": "tenis",
                            "official_price_co_cop": 949900,
                            "confidence": 0.92,
                            "reason": "Swoosh lateral con jaula ondulada Tn y cápsulas Air.",
                            "reference_url": "https://www.nike.com.co/air-max-plus",
                        },
                        {
                            "brand": "Nike",
                            "exact_model": "Air Max 97",
                            "style_code": "921826-001",
                            "category": "tenis",
                            "official_price_co_cop": 929900,
                            "confidence": 0.35,
                            "reason": "Silueta similar de líneas negras.",
                        },
                    ],
                },
                [{"title": "nike.com.co", "url": "https://www.nike.com.co/air-max-plus"}],
            )

        res = vision_analyzer.analyze_ross_item(
            tag_image_b64=_TINY_PNG_B64,
            garment_image_b64=_TINY_PNG_B64,
            ocr_lines=["ROSS", "REDUCED", "$59.00"],
            barcode="400258143902",
            api_key="dummy-key",
            fetcher=fake_gemini,
            use_local_ocr=False,
        )
        ext = res["extracted"]
        links = res["reference_links"]
        self.assertEqual(ext["analysis_mode"], "gemini_vision")
        self.assertEqual(ext["exact_model"], "Air Max Plus")
        self.assertEqual(ext["style_code"], "604133-050")
        self.assertFalse(ext["needs_model_confirmation"])
        self.assertEqual(len(res["candidates"]), 2)
        self.assertEqual(res["citations"][0]["url"], "https://www.nike.com.co/air-max-plus")
        self.assertIsNone(ext["manufacturer_upc"])
        self.assertEqual(ext["ross_internal_code"], "400258143902")
        self.assertIn("gl=co", links["google_shopping_url"])
        self.assertIn("mercadolibre.com.co", links["mercadolibre_url"])
        self.assertIn("lens.google.com", links["google_lens_url"])

    def test_fallback_without_api_key(self):
        res = vision_analyzer.analyze_ross_item(
            tag_image_b64=_TINY_PNG_B64,
            ocr_lines=["ROSS", "NIKE", "COMPARE AT $60.00", "$24.99", "CW2288-111"],
            api_key="",
            use_local_ocr=False,
        )
        ext = res["extracted"]
        self.assertEqual(ext["analysis_mode"], "local_ocr_ross")
        self.assertEqual(ext["ross_price_usd"], 24.99)
        self.assertEqual(ext["style_code"], "CW2288-111")
        self.assertTrue(ext["needs_model_confirmation"])


@unittest.skipUnless(HAS_FASTAPI, "fastapi no instalado en el entorno")
class RossUploadAndAnalyzeEndpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "ross.db")
        self.uploads_dir = os.path.join(self.tmp_dir, "uploads")
        self.env_path = os.path.join(self.tmp_dir, ".env")
        with open(self.env_path, "w", encoding="utf-8") as f:
            f.write("DISCORD_WEBHOOK_URL=https://example.invalid/hook\n")
        os.makedirs(self.uploads_dir, exist_ok=True)
        self._old_db = os.environ.get("ROPA_DB_PATH")
        self._old_up = os.environ.get("ROPA_UPLOADS_DIR")
        self._old_env = os.environ.get("ROPA_ENV_PATH")
        self._old_gem = os.environ.get("GEMINI_API_KEY")
        os.environ["ROPA_DB_PATH"] = self.db_path
        os.environ["ROPA_UPLOADS_DIR"] = self.uploads_dir
        os.environ["ROPA_ENV_PATH"] = self.env_path
        os.environ.pop("GEMINI_API_KEY", None)

    def tearDown(self):
        for k, old in (
            ("ROPA_DB_PATH", self._old_db),
            ("ROPA_UPLOADS_DIR", self._old_up),
            ("ROPA_ENV_PATH", self._old_env),
            ("GEMINI_API_KEY", self._old_gem),
        ):
            if old is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = old
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_analyze_saves_real_photos_and_gemini_key_env(self):
        st = vision_status_endpoint()
        self.assertFalse(st["gemini_configured"])
        self.assertEqual(st["model"], "gemini-4-hydrogen")
        self.assertIn("local_ocr_available", st)

        # Guardar GEMINI_API_KEY de prueba en .env temporal sin exponer la clave en la respuesta
        saved = save_gemini_key_endpoint(GeminiKeyIn(api_key="AIzaSyTestKey1234567890"))
        self.assertTrue(saved["ok"])
        self.assertTrue(saved["gemini_configured"])
        self.assertNotIn("AIzaSy", str(saved))
        with open(self.env_path, encoding="utf-8") as f:
            env_txt = f.read()
        self.assertIn("DISCORD_WEBHOOK_URL=https://example.invalid/hook", env_txt)
        self.assertIn("GEMINI_API_KEY=AIzaSyTestKey1234567890", env_txt)

        # Limpiar key antes de probar el analizador sin red externa
        os.environ.pop("GEMINI_API_KEY", None)

        analyzed = analyze_scan_endpoint(
            ScanAnalyzeIn(
                tag_image_b64=_TINY_PNG_B64,
                garment_image_b64=_TINY_PNG_B64,
                ocr_lines=["ROSS", "NIKE", "COMPARE AT $180.00", "REDUCED $59.00", "Air Max Plus", "604133-050"],
                barcode="400258143902",
                trm=3950.0,
                live_market=False,
            )
        )
        tag_url = analyzed["photo_urls"]["foto_etiqueta_url"]
        garment_url = analyzed["photo_urls"]["foto_prenda_url"]
        self.assertTrue(tag_url.startswith("/uploads/tag_"))
        self.assertTrue(garment_url.startswith("/uploads/garment_"))
        self.assertEqual(analyzed["extracted"]["ross_internal_code"], "400258143902")
        self.assertEqual(analyzed["market_reference"]["official_price_cop"], 949900)
        self.assertGreaterEqual(len(analyzed["candidates"]), 1)

        served = serve_upload(tag_url.split("/")[-1])
        self.assertTrue(os.path.exists(served.path))
        with self.assertRaises(HTTPException) as bad:
            serve_upload("../secret.txt")
        self.assertEqual(bad.exception.status_code, 400)

        created = create_scan_endpoint(
            ScanCreateIn(
                marca="Nike",
                categoria="tenis",
                modelo="Air Max Plus",
                ross_sku="400258143902",
                style_code="604133-050",
                is_clearance=True,
                precio_usd=59.0,
                compare_at_usd=180.0,
                foto_etiqueta_url=tag_url,
                foto_prenda_url=garment_url,
                google_shopping_url=analyzed["reference_links"]["google_shopping_url"],
                google_images_url=analyzed["reference_links"]["google_images_url"],
                mercadolibre_url=analyzed["reference_links"]["mercadolibre_url"],
                analysis_mode=analyzed["extracted"]["analysis_mode"],
            )
        )
        self.assertEqual(created["scan"]["tienda"], "Ross")
        self.assertEqual(created["scan"]["foto_etiqueta_url"], tag_url)
        listed = list_scans_endpoint(status="pendiente")["scans"]
        self.assertEqual(len(listed), 1)
        self.assertTrue(listed[0]["is_clearance"])
        self.assertIn("gl=co", listed[0]["google_shopping_url"])

    def test_persists_candidates_ocr_and_updates_price_without_duplicates(self):
        created = create_scan_endpoint(
            ScanCreateIn(
                marca="Nike",
                categoria="tenis",
                modelo="Air Max Plus",
                ross_sku="400258143902",
                style_code="604133-050",
                is_clearance=True,
                precio_usd=59.0,
                compare_at_usd=180.0,
                official_price_cop=949900,
                candidates=[
                    {
                        "brand": "Nike",
                        "exact_model": "Air Max Plus",
                        "style_code": "604133-050",
                        "category": "tenis",
                        "official_price_co_cop": 949900,
                        "confidence": 0.98,
                        "reason": "Líneas onduladas de TPU y logo Tn.",
                    }
                ],
                ocr_lines={"tag": ["ROSS", "REDUCED $59.00"], "garment": ["NIKE TN"]},
                analysis_mode="gemini_vision",
            )
        )
        scan_id = created["scan"]["id"]
        listed = list_scans_endpoint(status="pendiente")["scans"]
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["candidates"][0]["exact_model"], "Air Max Plus")
        self.assertEqual(listed[0]["ocr_lines"]["tag"], ["ROSS", "REDUCED $59.00"])

        # Corregir el precio actualiza el mismo registro y recalcula veredicto sin duplicar
        updated_res = update_scan_price_endpoint(scan_id, ScanPriceUpdateIn(precio_usd=130.0))
        self.assertEqual(updated_res["scan"]["id"], scan_id)
        self.assertEqual(updated_res["scan"]["precio_usd"], 130.0)
        self.assertEqual(updated_res["scan"]["veredicto"], "NO COMPRAR")
        self.assertEqual(len(list_scans_endpoint(status="pendiente")["scans"]), 1)

        # Una vez revisado por los Admins, no permite cambiar precio (409)
        review_scan_endpoint(scan_id, ScanReviewIn(decision="NO COMPRAR"))
        with self.assertRaises(HTTPException) as err:
            update_scan_price_endpoint(scan_id, ScanPriceUpdateIn(precio_usd=29.99))
        self.assertEqual(err.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()
