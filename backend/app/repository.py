"""Persistencia SQLite para el flujo operativo (espejo local de supabase/schema.sql)."""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "app_data.db")

_EXTRA_SCAN_COLUMNS = {
    "ross_sku": "TEXT",
    "style_code": "TEXT",
    "is_clearance": "INTEGER NOT NULL DEFAULT 0",
    "foto_etiqueta_url": "TEXT",
    "foto_prenda_url": "TEXT",
    "google_shopping_url": "TEXT",
    "google_images_url": "TEXT",
    "mercadolibre_url": "TEXT",
    "analysis_mode": "TEXT",
    "candidates_json": "TEXT",
    "ocr_lines_json": "TEXT",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_json_field(raw: Any, fallback: Any) -> Any:
    if isinstance(raw, (list, dict)):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            return json.loads(raw)
        except Exception:
            return fallback
    return fallback


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    d = dict(row)
    if "dims_in" in d and isinstance(d["dims_in"], str):
        try:
            d["dims_in"] = json.loads(d["dims_in"])
        except Exception:
            d["dims_in"] = None
    if "is_clearance" in d:
        d["is_clearance"] = bool(d["is_clearance"])
    if "candidates_json" in d:
        d["candidates"] = _parse_json_field(d.pop("candidates_json"), [])
    if "ocr_lines_json" in d:
        d["ocr_lines"] = _parse_json_field(d.pop("ocr_lines_json"), None)
    return d


class AppRepository:
    """Repositorio transaccional parametrizado para escaneos, revisiones, paquetes y pedidos."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.environ.get("ROPA_DB_PATH") or DEFAULT_DB_PATH
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS escaneos (
                    id TEXT PRIMARY KEY,
                    creado_en TEXT NOT NULL,
                    tienda TEXT NOT NULL,
                    marca TEXT,
                    categoria TEXT,
                    modelo TEXT,
                    talla TEXT,
                    upc TEXT,
                    ross_sku TEXT,
                    style_code TEXT,
                    is_clearance INTEGER NOT NULL DEFAULT 0,
                    precio_usd REAL NOT NULL,
                    compare_at_usd REAL,
                    weight_lb REAL NOT NULL DEFAULT 1.0,
                    dims_in TEXT,
                    trm REAL NOT NULL DEFAULT 3950.0,
                    veredicto TEXT NOT NULL,
                    estado_aprobacion TEXT NOT NULL DEFAULT 'pendiente',
                    precio_oficial_co_cop REAL,
                    descuento_vs_oficial REAL,
                    precio_venta_aprobado_cop REAL,
                    embalaje_cop REAL NOT NULL DEFAULT 5000,
                    comision_vendedor_cop REAL,
                    ganancia_neta_cop REAL,
                    margen REAL,
                    anna_tx_usd REAL,
                    landed_cost_cop REAL,
                    market_source TEXT,
                    foto_etiqueta_url TEXT,
                    foto_prenda_url TEXT,
                    google_shopping_url TEXT,
                    google_images_url TEXT,
                    mercadolibre_url TEXT,
                    analysis_mode TEXT,
                    candidates_json TEXT,
                    ocr_lines_json TEXT,
                    nota_equipo TEXT
                );

                CREATE TABLE IF NOT EXISTS paquetes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ciudad_origen TEXT NOT NULL DEFAULT 'Anna, TX',
                    codigo_postal TEXT NOT NULL DEFAULT '75409',
                    estado TEXT NOT NULL DEFAULT 'abierto',
                    creado_en TEXT NOT NULL,
                    enviado_en TEXT
                );

                CREATE TABLE IF NOT EXISTS pedidos (
                    id TEXT PRIMARY KEY,
                    origen TEXT NOT NULL,
                    escaneo_id TEXT REFERENCES escaneos(id),
                    oferta_url TEXT,
                    sku TEXT,
                    tienda TEXT NOT NULL,
                    marca TEXT NOT NULL,
                    modelo TEXT,
                    categoria TEXT,
                    talla TEXT,
                    precio_usd REAL NOT NULL,
                    envio_eeuu_usd REAL NOT NULL DEFAULT 0,
                    precio_oficial_co_cop REAL,
                    precio_venta_objetivo_cop REAL,
                    embalaje_cop REAL NOT NULL DEFAULT 5000,
                    comision_vendedor_cop REAL,
                    ganancia_estimada_cop REAL,
                    estado TEXT NOT NULL DEFAULT 'comprado',
                    paquete_id INTEGER REFERENCES paquetes(id),
                    precio_venta_cop REAL,
                    creado_en TEXT NOT NULL
                );
                """
            )
            # Migración segura idempotente para bases SQLite preexistentes
            existing_cols = {
                r["name"] for r in conn.execute("PRAGMA table_info(escaneos)").fetchall()
            }
            for col_name, col_def in _EXTRA_SCAN_COLUMNS.items():
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE escaneos ADD COLUMN {col_name} {col_def}")

            row = conn.execute(
                "SELECT id FROM paquetes WHERE estado = 'abierto' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO paquetes (ciudad_origen, codigo_postal, estado, creado_en) VALUES (?, ?, ?, ?)",
                    ("Anna, TX", "75409", "abierto", _now_iso()),
                )

    def create_scan(self, data: Dict[str, Any]) -> Dict[str, Any]:
        scan_id = str(data.get("id") or uuid.uuid4())
        now = str(data.get("creado_en") or _now_iso())
        dims_json = json.dumps(data["dims_in"]) if data.get("dims_in") else None
        candidates_json = (
            json.dumps(data["candidates"], ensure_ascii=False)
            if data.get("candidates")
            else None
        )
        ocr_lines_json = (
            json.dumps(data["ocr_lines"], ensure_ascii=False)
            if data.get("ocr_lines")
            else None
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO escaneos (
                    id, creado_en, tienda, marca, categoria, modelo, talla, upc,
                    ross_sku, style_code, is_clearance,
                    precio_usd, compare_at_usd, weight_lb, dims_in, trm,
                    veredicto, estado_aprobacion, precio_oficial_co_cop, descuento_vs_oficial,
                    precio_venta_aprobado_cop, embalaje_cop, comision_vendedor_cop,
                    ganancia_neta_cop, margen, anna_tx_usd, landed_cost_cop, market_source,
                    foto_etiqueta_url, foto_prenda_url, google_shopping_url, google_images_url,
                    mercadolibre_url, analysis_mode, candidates_json, ocr_lines_json, nota_equipo
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?, ?
                )
                """,
                (
                    scan_id,
                    now,
                    data["tienda"],
                    data.get("marca"),
                    data.get("categoria"),
                    data.get("modelo"),
                    data.get("talla"),
                    data.get("upc"),
                    data.get("ross_sku"),
                    data.get("style_code"),
                    1 if data.get("is_clearance") else 0,
                    float(data["precio_usd"]),
                    data.get("compare_at_usd"),
                    float(data.get("weight_lb", 1.0)),
                    dims_json,
                    float(data.get("trm", 3950.0)),
                    data["veredicto"],
                    data.get("estado_aprobacion", "pendiente"),
                    data.get("precio_oficial_co_cop"),
                    data.get("descuento_vs_oficial"),
                    data.get("precio_venta_aprobado_cop"),
                    float(data.get("embalaje_cop", 5000.0)),
                    data.get("comision_vendedor_cop"),
                    data.get("ganancia_neta_cop"),
                    data.get("margen"),
                    data.get("anna_tx_usd"),
                    data.get("landed_cost_cop"),
                    data.get("market_source"),
                    data.get("foto_etiqueta_url"),
                    data.get("foto_prenda_url"),
                    data.get("google_shopping_url"),
                    data.get("google_images_url"),
                    data.get("mercadolibre_url"),
                    data.get("analysis_mode"),
                    candidates_json,
                    ocr_lines_json,
                    data.get("nota_equipo"),
                ),
            )
            row = conn.execute("SELECT * FROM escaneos WHERE id = ?", (scan_id,)).fetchone()
        return _row_to_dict(row)  # type: ignore[return-value]

    def list_scans(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM escaneos WHERE estado_aprobacion = ? ORDER BY creado_en DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM escaneos ORDER BY creado_en DESC").fetchall()
        return [_row_to_dict(r) for r in rows if r is not None]  # type: ignore[misc]

    def get_scan(self, scan_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM escaneos WHERE id = ?", (scan_id,)).fetchone()
        return _row_to_dict(row)

    def review_scan(self, scan_id: str, review: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            existing = conn.execute("SELECT * FROM escaneos WHERE id = ?", (scan_id,)).fetchone()
            if existing is None:
                return None
            conn.execute(
                """
                UPDATE escaneos
                SET veredicto = ?,
                    estado_aprobacion = ?,
                    precio_oficial_co_cop = ?,
                    descuento_vs_oficial = ?,
                    precio_venta_aprobado_cop = ?,
                    embalaje_cop = ?,
                    comision_vendedor_cop = ?,
                    ganancia_neta_cop = ?,
                    margen = ?,
                    landed_cost_cop = ?,
                    nota_equipo = ?
                WHERE id = ?
                """,
                (
                    review["veredicto"],
                    review["estado_aprobacion"],
                    review.get("precio_oficial_co_cop"),
                    review.get("descuento_vs_oficial"),
                    review.get("precio_venta_aprobado_cop"),
                    float(review.get("embalaje_cop", existing["embalaje_cop"])),
                    review.get("comision_vendedor_cop"),
                    review.get("ganancia_neta_cop"),
                    review.get("margen"),
                    review.get("landed_cost_cop", existing["landed_cost_cop"]),
                    review.get("nota_equipo"),
                    scan_id,
                ),
            )
            row = conn.execute("SELECT * FROM escaneos WHERE id = ?", (scan_id,)).fetchone()
        return _row_to_dict(row)

    def update_scan_price(self, scan_id: str, update: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            existing = conn.execute("SELECT * FROM escaneos WHERE id = ?", (scan_id,)).fetchone()
            if existing is None:
                return None
            conn.execute(
                """
                UPDATE escaneos
                SET precio_usd = ?,
                    veredicto = ?,
                    precio_venta_aprobado_cop = ?,
                    comision_vendedor_cop = ?,
                    ganancia_neta_cop = ?,
                    margen = ?,
                    anna_tx_usd = ?,
                    landed_cost_cop = ?
                WHERE id = ?
                """,
                (
                    float(update["precio_usd"]),
                    update["veredicto"],
                    update.get("precio_venta_aprobado_cop"),
                    update.get("comision_vendedor_cop"),
                    update.get("ganancia_neta_cop"),
                    update.get("margen"),
                    update.get("anna_tx_usd"),
                    update.get("landed_cost_cop"),
                    scan_id,
                ),
            )
            row = conn.execute("SELECT * FROM escaneos WHERE id = ?", (scan_id,)).fetchone()
        return _row_to_dict(row)

    def get_or_create_open_package(self) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM paquetes WHERE estado = 'abierto' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if row is None:
                cur = conn.execute(
                    "INSERT INTO paquetes (ciudad_origen, codigo_postal, estado, creado_en) VALUES (?, ?, ?, ?)",
                    ("Anna, TX", "75409", "abierto", _now_iso()),
                )
                row = conn.execute("SELECT * FROM paquetes WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _row_to_dict(row)  # type: ignore[return-value]

    def list_packages(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM paquetes ORDER BY id DESC").fetchall()
        return [_row_to_dict(r) for r in rows if r is not None]  # type: ignore[misc]

    def ship_open_package(self) -> Dict[str, Any]:
        now = _now_iso()
        pkg = self.get_or_create_open_package()
        with self._connect() as conn:
            conn.execute(
                "UPDATE paquetes SET estado = 'enviado', enviado_en = ? WHERE id = ?",
                (now, pkg["id"]),
            )
            conn.execute(
                "UPDATE pedidos SET estado = 'enviado' WHERE paquete_id = ? AND estado IN ('comprado', 'en_casillero')",
                (pkg["id"],),
            )
            shipped = conn.execute("SELECT * FROM paquetes WHERE id = ?", (pkg["id"],)).fetchone()
            cur = conn.execute(
                "INSERT INTO paquetes (ciudad_origen, codigo_postal, estado, creado_en) VALUES (?, ?, ?, ?)",
                ("Anna, TX", "75409", "abierto", now),
            )
            next_pkg = conn.execute("SELECT * FROM paquetes WHERE id = ?", (cur.lastrowid,)).fetchone()
        return {
            "shipped_package": _row_to_dict(shipped),
            "next_open_package": _row_to_dict(next_pkg),
        }

    def create_order(self, data: Dict[str, Any]) -> Dict[str, Any]:
        order_id = str(data.get("id") or uuid.uuid4())
        pkg_id = data.get("paquete_id") or self.get_or_create_open_package()["id"]
        now = str(data.get("creado_en") or _now_iso())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pedidos (
                    id, origen, escaneo_id, oferta_url, sku, tienda, marca, modelo,
                    categoria, talla, precio_usd, envio_eeuu_usd,
                    precio_oficial_co_cop, precio_venta_objetivo_cop,
                    embalaje_cop, comision_vendedor_cop, ganancia_estimada_cop,
                    estado, paquete_id, precio_venta_cop, creado_en
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?
                )
                """,
                (
                    order_id,
                    data["origen"],
                    data.get("escaneo_id"),
                    data.get("oferta_url"),
                    data.get("sku"),
                    data["tienda"],
                    data["marca"],
                    data.get("modelo"),
                    data.get("categoria"),
                    data.get("talla"),
                    float(data["precio_usd"]),
                    float(data.get("envio_eeuu_usd", 0.0)),
                    data.get("precio_oficial_co_cop"),
                    data.get("precio_venta_objetivo_cop"),
                    float(data.get("embalaje_cop", 5000.0)),
                    data.get("comision_vendedor_cop"),
                    data.get("ganancia_estimada_cop"),
                    data.get("estado", "comprado"),
                    pkg_id,
                    data.get("precio_venta_cop"),
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM pedidos WHERE id = ?", (order_id,)).fetchone()
        return _row_to_dict(row)  # type: ignore[return-value]

    def list_orders(self, package_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if package_id is not None:
                rows = conn.execute(
                    "SELECT * FROM pedidos WHERE paquete_id = ? ORDER BY creado_en DESC",
                    (package_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM pedidos ORDER BY creado_en DESC").fetchall()
        return [_row_to_dict(r) for r in rows if r is not None]  # type: ignore[misc]

    def update_order_status(
        self, order_id: str, status: str, actual_sale_cop: Optional[float] = None
    ) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            existing = conn.execute("SELECT * FROM pedidos WHERE id = ?", (order_id,)).fetchone()
            if existing is None:
                return None
            sale_val = actual_sale_cop if actual_sale_cop is not None else existing["precio_venta_cop"]
            conn.execute(
                "UPDATE pedidos SET estado = ?, precio_venta_cop = ? WHERE id = ?",
                (status, sale_val, order_id),
            )
            row = conn.execute("SELECT * FROM pedidos WHERE id = ?", (order_id,)).fetchone()
        return _row_to_dict(row)

    def delete_order(self, order_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM pedidos WHERE id = ?", (order_id,))
            return cur.rowcount > 0
