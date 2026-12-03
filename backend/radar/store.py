"""Historial de precios y alertas enviadas (SQLite local; luego Supabase)."""
import sqlite3
import time
from typing import Any, Dict, List, Optional, Tuple

DAY = 86400


class Store:
    def __init__(self, path: str = "radar.db"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS prices (key TEXT, price REAL, ts REAL);
            CREATE INDEX IF NOT EXISTS prices_key ON prices(key, ts);
            CREATE TABLE IF NOT EXISTS alerts (key TEXT PRIMARY KEY, price REAL, ts REAL);
        """)

    def record(self, key: str, price: float, ts: Optional[float] = None) -> None:
        self.db.execute("INSERT INTO prices VALUES (?,?,?)", (key, price, ts or time.time()))
        self.db.commit()

    def history_30d(self, key: str, now: Optional[float] = None) -> Tuple[Optional[float], Optional[float], int]:
        """(promedio, mínimo, cantidad) de los precios vistos en 30 días, sin contar la corrida actual."""
        now = now or time.time()
        avg, low, n = self.db.execute(
            "SELECT AVG(price), MIN(price), COUNT(*) FROM prices WHERE key=? AND ts>=? AND ts<?",
            (key, now - 30 * DAY, now - 60)).fetchone()
        return (avg, low, n) if n else (None, None, 0)

    def avg_30d(self, key: str, now: Optional[float] = None) -> Optional[float]:
        avg, _, n = self.history_30d(key, now)
        return avg if n >= 3 else None

    def should_alert(self, key: str, price: float, now: Optional[float] = None) -> bool:
        """Una alerta por producto, salvo que baje otro 5 % o pasen 7 días."""
        now = now or time.time()
        row = self.db.execute("SELECT price, ts FROM alerts WHERE key=?", (key,)).fetchone()
        return row is None or price <= row[0] * 0.95 or now - row[1] > 7 * DAY

    def mark_alerted(self, key: str, price: float, now: Optional[float] = None) -> None:
        self.db.execute("INSERT OR REPLACE INTO alerts VALUES (?,?,?)", (key, price, now or time.time()))
        self.db.commit()

    def list_alerts(self, limit: int = 30) -> List[Dict[str, Any]]:
        rows = self.db.execute(
            "SELECT key, price, ts FROM alerts ORDER BY ts DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [{"key": r[0], "price_usd": float(r[1]), "ts": float(r[2])} for r in rows]

    def clear_alerts(self) -> int:
        cur = self.db.execute("DELETE FROM alerts")
        self.db.commit()
        return int(cur.rowcount or 0)
