"""
Historical data storage using SQLite
"""

import json
import logging
import os
import sqlite3
from datetime import datetime
from typing import List, Optional, Dict
from pathlib import Path

logger = logging.getLogger(__name__)


class DataStore:
    def __init__(self, db_path: str = "data/sentinel.db"):
        self.db_path = db_path
        self._ensure_dir()
        self._init_db()

    def _ensure_dir(self):
        """Create data directory if not exists"""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Fund price history
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fund_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL,
                name TEXT,
                price REAL,
                nav REAL,
                premium REAL,
                source TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Alerts history
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL,
                name TEXT,
                alert_type TEXT,
                premium REAL,
                price REAL,
                nav REAL,
                sent BOOLEAN DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # News/Announcements
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS announcements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                news_id TEXT UNIQUE,
                title TEXT,
                url TEXT,
                time TEXT,
                sent BOOLEAN DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fund_code ON fund_prices(code)")
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_fund_time ON fund_prices(timestamp)"
        )
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_alert_code ON alerts(code)")
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_news_id ON announcements(news_id)"
        )

        conn.commit()
        conn.close()
        logger.info(f"Database initialized: {self.db_path}")

    def save_fund_price(
        self,
        code: str,
        name: str,
        price: float,
        nav: float,
        premium: float,
        source: str,
    ):
        """Save fund price snapshot"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO fund_prices (code, name, price, nav, premium, source)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (code, name, price, nav, premium, source),
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Failed to save price: {e}")

    def save_alert(
        self,
        code: str,
        name: str,
        alert_type: str,
        premium: float,
        price: float,
        nav: float,
    ):
        """Save alert record"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO alerts (code, name, alert_type, premium, price, nav)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (code, name, alert_type, premium, price, nav),
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Failed to save alert: {e}")

    def save_announcement(self, news_id: str, title: str, url: str, time: str):
        """Save announcement if new"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR IGNORE INTO announcements (news_id, title, url, time)
                VALUES (?, ?, ?, ?)
            """,
                (news_id, title, url, time),
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Failed to save announcement: {e}")

    def get_latest_price(self, code: str) -> Optional[Dict]:
        """Get latest price for a fund"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT price, nav, premium, timestamp 
                FROM fund_prices 
                WHERE code = ? 
                ORDER BY timestamp DESC LIMIT 1
            """,
                (code,),
            )
            row = cursor.fetchone()
            conn.close()

            if row:
                return {
                    "price": row[0],
                    "nav": row[1],
                    "premium": row[2],
                    "timestamp": row[3],
                }
        except Exception as e:
            logger.error(f"Failed to get latest price: {e}")
        return None

    def get_price_history(self, code: str, days: int = 7) -> List[Dict]:
        """Get price history for a fund"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT price, nav, premium, timestamp 
                FROM fund_prices 
                WHERE code = ? AND timestamp >= datetime('now', '-' || ? || ' days')
                ORDER BY timestamp ASC
            """,
                (code, days),
            )
            rows = cursor.fetchall()
            conn.close()

            return [
                {"price": r[0], "nav": r[1], "premium": r[2], "timestamp": r[3]}
                for r in rows
            ]
        except Exception as e:
            logger.error(f"Failed to get history: {e}")
        return []

    def get_alert_stats(self, code: str, days: int = 30) -> Dict:
        """Get alert statistics for a fund"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT alert_type, COUNT(*) 
                FROM alerts 
                WHERE code = ? AND timestamp >= datetime('now', '-' || ? || ' days')
                GROUP BY alert_type
            """,
                (code, days),
            )
            rows = cursor.fetchall()
            conn.close()

            stats = {"high": 0, "low": 0}
            for alert_type, count in rows:
                if alert_type in stats:
                    stats[alert_type] = count
            return stats
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
        return stats

    def cleanup_old_data(self, days: int = 90):
        """Clean up old data (default: keep 90 days)"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                DELETE FROM fund_prices 
                WHERE timestamp < datetime('now', '-' || ? || ' days')
            """,
                (days,),
            )
            deleted = cursor.rowcount
            conn.commit()
            conn.close()
            logger.info(f"Cleaned up {deleted} old price records")
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")


if __name__ == "__main__":
    # Test database
    store = DataStore("test.db")
    store.save_fund_price("161226", "Test Fund", 1.5, 1.4, 7.14, "test")
    print("Database test passed")
