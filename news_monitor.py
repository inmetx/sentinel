"""
Announcement monitoring module (巨潮资讯网)
"""

import logging
import re
import time
from datetime import datetime
from typing import List, Optional, Dict

logger = logging.getLogger(__name__)


class AnnouncementMonitor:
    def __init__(self, config: dict):
        self.config = config
        self.session = None
        self.last_news_id = None
        self._init_session()

    def _init_session(self):
        try:
            import requests

            self.session = requests.Session()
            self.session.headers.update(
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
            )
        except ImportError:
            logger.warning("requests not available")

    def check_announcements(self, stock_codes: List[str] = None) -> List[Dict]:
        """Check for new announcements"""
        if stock_codes is None:
            stock_codes = ["161226"]  # Default

        new_announcements = []

        for code in stock_codes:
            announcements = self._fetch_announcements(code)
            if announcements:
                # Filter new ones
                for ann in announcements:
                    if ann["id"] != self.last_news_id:
                        new_announcements.append(ann)

                # Update latest ID
                if announcements:
                    self.last_news_id = announcements[0]["id"]

        return new_announcements

    def _fetch_announcements(self, code: str) -> List[Dict]:
        """Fetch announcements from 巨潮资讯网"""
        try:
            # 巨潮资讯网 API
            url = "http://www.cninfo.com.cn/new/hisAnnouncement/query"
            params = {
                "pageNum": 1,
                "pageSize": 5,
                "tabName": "fulltext",
                "column": "szse",
                "seDate": "",
                "searchkey": "",
                "category": "",
                "isHLtitle": "true",
                "stock": code,
            }

            resp = self.session.post(url, data=params, timeout=10)
            if resp.status_code != 200:
                return []

            data = resp.json()
            announcements = []

            for item in data.get("announcements", []):
                announcements.append(
                    {
                        "id": str(item.get("announcementId", "")),
                        "title": item.get("announcementTitle", ""),
                        "url": f"http://static.cninfo.com.cn/finalpage/{item.get('adjunctUrl', '')}",
                        "time": item.get("announcementTime", ""),
                        "stock": code,
                    }
                )

            return announcements

        except Exception as e:
            logger.warning(f"Failed to fetch announcements for {code}: {e}")
            return []


class ChinaMarketTime:
    """A-share market time utilities"""

    @staticmethod
    def is_trading_hours() -> bool:
        """Check if current time is during A-share trading hours"""
        import datetime

        now = datetime.datetime.now()

        # Weekend check
        if now.weekday() >= 5:
            return False

        # Time range: 09:15 - 15:10
        hour = now.hour
        minute = now.minute

        current_minutes = hour * 60 + minute
        start_minutes = 9 * 60 + 15  # 09:15
        end_minutes = 15 * 60 + 10  # 15:10

        return start_minutes <= current_minutes <= end_minutes

    @staticmethod
    def is_holiday() -> bool:
        """Check if today is a holiday (simplified version)"""
        import datetime

        now = datetime.datetime.now()

        # Simplified: check common holiday periods
        # In production, use official API
        month = now.month
        day = now.day

        # New Year
        if month == 1 and day <= 3:
            return True
        # National Day
        if month == 10 and 1 <= day <= 7:
            return True
        # May Day
        if month == 5 and 1 <= day <= 3:
            return True
        # Mid-Autumn (approximate)
        if month == 9 and 15 <= day <= 17:
            return True
        # Qingming (approximate)
        if month == 4 and 4 <= day <= 6:
            return True

        return False
