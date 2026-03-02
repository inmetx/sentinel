#!/usr/bin/env python3
"""
Silver Sentry Monitor - Enhanced Version
Multi-fund monitoring with notification support
"""

import argparse
import json
import logging
import random
import signal
import sys
import time
import os
from datetime import datetime
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from data_fetcher import FundMonitor, DataFetcher
from notifier import NotificationManager, NewsNotificationManager
from database import DataStore
from news_monitor import AnnouncementMonitor, ChinaMarketTime


class Sentinel:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.running = True
        self._setup_logging()

        # Initialize components
        self.fund_monitor = FundMonitor(config_path)
        self.notifier = NotificationManager(self.config)
        self.news_notifier = NewsNotificationManager(self.config)

        # Database
        db_config = self.config.get("database", {})
        if db_config.get("enabled", True):
            db_path = db_config.get("path", "data/sentinel.db")
            self.store = DataStore(db_path)
        else:
            self.store = None

        # News monitor
        self.news_monitor = AnnouncementMonitor(self.config)

        # Market time
        self.market = ChinaMarketTime()

        # Intervals
        self.interval_trading = self.config.get("monitoring", {}).get(
            "interval_trading", 120
        )
        self.interval_idle = self.config.get("monitoring", {}).get(
            "interval_idle", 3600
        )
        self.jitter = self.config.get("monitoring", {}).get("jitter_percent", 10)

        # Signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _load_config(self, path: str) -> dict:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _setup_logging(self):
        log_config = self.config.get("logging", {})
        level = log_config.get("level", "INFO")
        log_file = log_config.get("file", "sentinel.log")

        logging.basicConfig(
            level=getattr(logging, level),
            format="%(asctime)s [%(levelname)s] %(message)s",
            handlers=[
                logging.FileHandler(log_file, encoding="utf-8"),
                logging.StreamHandler(),
            ],
        )

    def _signal_handler(self, signum, frame):
        logging.info("Received shutdown signal, stopping...")
        self.running = False

    def _get_interval(self) -> int:
        """Get appropriate interval based on market status"""
        if self.market.is_trading_hours() and not self.market.is_holiday():
            return self.interval_trading
        return self.interval_idle

    def _add_jitter(self, base_interval: int) -> int:
        """Add random jitter to interval"""
        jitter_range = base_interval * self.jitter / 100
        return int(base_interval + random.uniform(-jitter_range, jitter_range))

    def run(self):
        """Main monitoring loop"""
        logging.info("=" * 50)
        logging.info("Silver Sentry Monitor Started")
        logging.info(f"Trading interval: {self.interval_trading}s")
        logging.info(f"Idle interval: {self.interval_idle}s")
        logging.info("=" * 50)

        while self.running:
            try:
                # Check funds
                alerts = self.fund_monitor.check_funds()

                if alerts:
                    logging.info(f"Found {len(alerts)} threshold violations")

                    # Save to database
                    if self.store:
                        for alert in alerts:
                            self.store.save_alert(
                                alert["code"],
                                alert["name"],
                                alert["type"],
                                alert["premium"],
                                alert["price"],
                                alert["nav"],
                            )

                    # Send notifications
                    if self.notifier.send_alert(alerts):
                        logging.info("Alert notification sent")
                    else:
                        logging.info("Alert not sent (cooldown or failed)")
                else:
                    logging.debug("All funds within normal range")

                # Save price data
                if self.store:
                    funds = self.config.get("funds", [])
                    enabled = [f["code"] for f in funds if f.get("enabled", True)]
                    results = self.fund_monitor.fetcher.get_multiple_funds(enabled)
                    for code, data in results.items():
                        self.store.save_fund_price(
                            code,
                            data.name,
                            data.price,
                            data.nav,
                            data.premium,
                            data.source,
                        )

                # Check announcements (no cooldown)
                news = self.news_monitor.check_announcements(["161226"])
                if news and self.news_notifier.send_news(news):
                    logging.info("New announcement detected and sent")
                    if self.store:
                        for n in news:
                            self.store.save_announcement(
                                n["id"], n["title"], n["url"], n["time"]
                            )

            except Exception as e:
                logging.error(f"Main loop error: {e}", exc_info=True)

            # Sleep with jitter
            interval = self._get_interval()
            actual_sleep = self._add_jitter(interval)
            logging.debug(f"Sleeping for {actual_sleep}s (base: {interval}s)")
            time.sleep(actual_sleep)

        logging.info("Sentinel stopped")


def main():
    parser = argparse.ArgumentParser(description="Silver Sentry Monitor")
    parser.add_argument(
        "-c", "--config", default="config.json", help="Config file path"
    )
    parser.add_argument("--version", action="version", version="Sentinel v2.0")
    args = parser.parse_args()

    # Change to script directory
    os.chdir(Path(__file__).parent)

    sentinel = Sentinel(args.config)
    sentinel.run()


if __name__ == "__main__":
    main()
