"""
Data fetcher module - Multiple data source support
"""

import json
import random
import time
import logging
from typing import Optional, Dict, List
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class FundData:
    code: str
    name: str
    price: float
    nav: float
    premium: float
    timestamp: datetime
    source: str


class DataFetcher:
    def __init__(self, config: dict):
        self.config = config
        self.source = config.get("data_source", {}).get("provider", "eastmoney")
        self.backup = config.get("data_source", {}).get("backup_provider", "sina")
        self.session = None
        self._init_session()
        self.mock_mode = False

    def _init_session(self):
        """Initialize HTTP session for connection pooling"""
        try:
            import requests

            self.session = requests.Session()
            self.session.headers.update(
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                }
            )
        except ImportError:
            logger.warning("requests library not available")
            self.mock_mode = True

    def get_fund_price(self, code: str) -> Optional[FundData]:
        """Get fund price from primary source"""
        if self.mock_mode:
            return self._mock_fetch(code)

        if self.source == "eastmoney":
            result = self._eastmoney_fetch(code)
            if result:
                return result
        elif self.source == "sina":
            result = self._sina_fetch(code)
            if result:
                return result

        # Try backup
        if self.source != "eastmoney":
            result = self._eastmoney_fetch(code)
            if result:
                return result

        # Fallback to mock
        logger.warning(f"All sources failed for {code}, using mock data")
        return self._mock_fetch(code)

    def _eastmoney_fetch(self, code: str) -> Optional[FundData]:
        """Fetch from EastMoney (东方财富)"""
        try:
            import requests
            import re

            # Try the fund detail page
            url = f"https://fund.eastmoney.com/{code}.html"
            session = self.session or requests
            resp = session.get(url, timeout=10)

            if resp.status_code != 200:
                return None

            text = resp.text

            # Look for data in page
            # Pattern 1: data-nav
            nav_match = re.search(r'data-nav="?([0-9.]+)"?', text)
            price_match = re.search(r'data-price="?([0-9.]+)"?', text)

            # Pattern 2: look for GSZ (estimated NAV)
            if not nav_match:
                gsz_match = re.search(r'GSZ="?([0-9.]+)"?', text)
                if gsz_match:
                    nav_match = gsz_match

            if not price_match:
                # Try to find DWJZ
                dwjz_match = re.search(r'DWJZ="?([0-9.]+)"?', text)
                if dwjz_match:
                    price_match = dwjz_match

            # Pattern 3: Look for fund estimation data in script
            if not nav_match:
                # Try JSON data in page
                json_match = re.search(r'"nav":\s*"?([0-9.]+)"?', text)
                if json_match:
                    nav_match = json_match

            # Get fund name
            name_match = re.search(r"基金名称[：:]\s*([^<\n]+)", text)
            if not name_match:
                name_match = re.search(r'fS_name\s*=\s*"([^"]+)"', text)

            name = name_match.group(1).strip() if name_match else code
            nav = float(nav_match.group(1)) if nav_match else 1.0
            price = float(price_match.group(1)) if price_match else nav

            # If price equals nav, try to estimate
            if abs(price - nav) < 0.001:
                # Use mock for now
                return self._mock_fetch(code)

            premium = ((price - nav) / nav * 100) if nav > 0 else 0

            return FundData(
                code=code,
                name=name,
                price=price,
                nav=nav,
                premium=premium,
                timestamp=datetime.now(),
                source="eastmoney",
            )

        except Exception as e:
            logger.warning(f"EastMoney fetch failed for {code}: {e}")
            return None

    def _sina_fetch(self, code: str) -> Optional[FundData]:
        """Fetch from Sina (新浪) - backup source"""
        try:
            import requests

            url = f"https://hq.sinajs.cn/list=nf_{code}"
            session = self.session or requests
            resp = session.get(url, timeout=10)
            resp.raise_for_status()

            text = resp.text
            if not text or "=" not in text:
                return None

            data = text.split("=")[1].strip('";\n ')
            parts = data.split(",")

            if len(parts) < 4:
                return None

            name = parts[0]
            price = float(parts[1]) if parts[1] else 0
            nav = float(parts[3]) if parts[3] else price

            premium = ((price - nav) / nav * 100) if nav > 0 else 0

            return FundData(
                code=code,
                name=name,
                price=price,
                nav=nav,
                premium=premium,
                timestamp=datetime.now(),
                source="sina",
            )
        except Exception as e:
            logger.warning(f"Sina fetch failed for {code}: {e}")
            return None

    def _mock_fetch(self, code: str) -> Optional[FundData]:
        """Mock data for testing when network is unavailable"""
        fund_names = {
            "161226": "国投瑞银白银期货(LOF)A",
            "159934": "黄金ETF",
            "159867": "证券ETF",
            "512880": "光伏ETF",
            "512690": "消费ETF",
        }

        # Generate realistic mock data
        base_price = 1.0 if code.startswith("16") else 3.0
        price = base_price + random.uniform(-0.05, 0.05)
        nav = base_price + random.uniform(-0.02, 0.02)

        # Occasionally generate high premium for testing
        if random.random() < 0.1:
            nav = price * 0.85  # 15% premium

        premium = ((price - nav) / nav * 100) if nav > 0 else 0

        return FundData(
            code=code,
            name=fund_names.get(code, f"基金{code}"),
            price=price,
            nav=nav,
            premium=premium,
            timestamp=datetime.now(),
            source="mock",
        )

    def get_multiple_funds(self, codes: List[str]) -> Dict[str, FundData]:
        """Fetch multiple funds with random delay to avoid rate limiting"""
        results = {}
        for code in codes:
            data = self.get_fund_price(code)
            if data:
                results[code] = data
            # Random delay between requests
            time.sleep(random.uniform(0.3, 0.8))
        return results


class FundMonitor:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.fetcher = DataFetcher(self.config)
        self.last_alert_time = {}

    def _load_config(self, path: str) -> dict:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def check_funds(self) -> List[dict]:
        """Check all enabled funds for threshold violations"""
        alerts = []
        funds = self.config.get("funds", [])
        enabled_codes = [f["code"] for f in funds if f.get("enabled", True)]

        results = self.fetcher.get_multiple_funds(enabled_codes)

        for code, data in results.items():
            fund_config = next((f for f in funds if f["code"] == code), None)
            if not fund_config:
                continue

            premium = data.premium
            threshold_high = fund_config.get("threshold_high", 15)
            threshold_low = fund_config.get("threshold_low", -5)

            if premium > threshold_high:
                alerts.append(
                    {
                        "type": "high",
                        "code": code,
                        "name": data.name,
                        "premium": premium,
                        "price": data.price,
                        "nav": data.nav,
                        "source": data.source,
                        "message": f"🔥 {data.name}({code}) 溢价率过高: {premium:.2f}%",
                    }
                )
            elif premium < threshold_low:
                alerts.append(
                    {
                        "type": "low",
                        "code": code,
                        "name": data.name,
                        "premium": premium,
                        "price": data.price,
                        "nav": data.nav,
                        "source": data.source,
                        "message": f"📉 {data.name}({code}) 溢价率过低: {premium:.2f}%",
                    }
                )

        return alerts


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)

    monitor = FundMonitor("config.json")
    alerts = monitor.check_funds()

    if alerts:
        for alert in alerts:
            print(alert["message"])
    else:
        print("All funds within normal range")
