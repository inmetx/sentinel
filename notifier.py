"""
Notification module - Multi-channel support
"""

import json
import logging
import time
from typing import List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class NotificationManager:
    def __init__(self, config: dict):
        self.config = config
        self.notification_config = config.get("notification", {})
        self.cooldown = self.notification_config.get("cooldown_seconds", 300)
        self.last_send_time = {}  # Track per-fund last alert time

    def should_send(self, code: str) -> bool:
        """Check if cooldown has passed for this fund"""
        now = time.time()
        last_time = self.last_send_time.get(code, 0)
        return (now - last_time) >= self.cooldown

    def send_alert(self, alerts: List[dict]) -> bool:
        """Send alerts through all enabled channels"""
        if not alerts:
            return False

        # Filter alerts by cooldown
        filtered = [a for a in alerts if self.should_send(a["code"])]
        if not filtered:
            logger.info("All alerts in cooldown period")
            return False

        message = self._format_message(filtered)
        success = False

        # Telegram notification
        if self.notification_config.get("telegram", {}).get("enabled"):
            if self._send_telegram(message):
                success = True
                # Update cooldown
                for alert in filtered:
                    self.last_send_time[alert["code"]] = time.time()

        # Webhook notification
        if self.notification_config.get("webhook", {}).get("enabled"):
            if self._send_webhook(message, filtered):
                success = True

        return success

    def _format_message(self, alerts: List[dict]) -> str:
        """Format alerts as Markdown message"""
        lines = ["📊 **基金溢价监控预警**", ""]

        for alert in alerts:
            emoji = "🔴" if alert["type"] == "high" else "🟢"
            lines.append(f"{emoji} **{alert['name']}** ({alert['code']})")
            lines.append(f"   • 溢价率: `{alert['premium']:.2f}%`")
            lines.append(f"   • 现价: ¥{alert['price']:.4f}")
            lines.append(f"   • 估值: ¥{alert['nav']:.4f}")
            lines.append("")

        lines.append(f"⏰ 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        return "\n".join(lines)

    def _send_telegram(self, message: str) -> bool:
        """Send via Telegram Bot API"""
        try:
            import requests

            config = self.notification_config.get("telegram", {})
            token = config.get("bot_token", "")
            chat_id = config.get("chat_id", "")

            if not token or not chat_id:
                logger.warning("Telegram token or chat_id not configured")
                return False

            url = f"https://api.telegram.org/bot{token}/sendMessage"
            data = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}

            resp = requests.post(url, json=data, timeout=10)
            if resp.status_code == 200:
                logger.info("Telegram notification sent successfully")
                return True
            else:
                logger.error(f"Telegram send failed: {resp.text}")
                return False

        except Exception as e:
            logger.error(f"Telegram notification error: {e}")
            return False

    def _send_webhook(self, message: str, alerts: List[dict]) -> bool:
        """Send via generic Webhook"""
        try:
            import requests

            config = self.notification_config.get("webhook", {})
            url = config.get("url", "")

            if not url:
                logger.warning("Webhook URL not configured")
                return False

            # Format payload
            payload = {
                "text": message,
                "alerts": alerts,
                "timestamp": datetime.now().isoformat(),
            }

            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code < 400:
                logger.info("Webhook notification sent")
                return True
            else:
                logger.error(f"Webhook failed: {resp.status_code}")
                return False

        except Exception as e:
            logger.error(f"Webhook error: {e}")
            return False


class NewsNotificationManager:
    """Separate manager for news/announcement alerts (no cooldown)"""

    def __init__(self, config: dict):
        self.config = config
        self.notification_config = config.get("notification", {})

    def send_news(self, news_list: List[dict]) -> bool:
        """Send news alerts immediately (no cooldown)"""
        if not news_list:
            return False

        message = self._format_news_message(news_list)

        success = False
        if self.notification_config.get("telegram", {}).get("enabled"):
            if self._send_telegram(message):
                success = True

        if self.notification_config.get("webhook", {}).get("enabled"):
            if self._send_webhook(message, news_list):
                success = True

        return success

    def _format_news_message(self, news_list: List[dict]) -> str:
        """Format news as Markdown"""
        lines = ["📰 **最新公告监控**", ""]

        for news in news_list:
            lines.append(f"📄 **{news.get('title', '无标题')[:50]}**")
            lines.append(f"   🔗 [查看原文]({news.get('url', '')})")
            lines.append(f"   ⏰ {news.get('time', '')}")
            lines.append("")

        lines.append(f"⏰ 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        return "\n".join(lines)

    def _send_telegram(self, message: str) -> bool:
        """Send via Telegram"""
        try:
            import requests

            config = self.notification_config.get("telegram", {})
            token = config.get("bot_token", "")
            chat_id = config.get("chat_id", "")

            if not token or not chat_id:
                return False

            url = f"https://api.telegram.org/bot{token}/sendMessage"
            data = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}

            resp = requests.post(url, json=data, timeout=10)
            return resp.status_code == 200

        except Exception as e:
            logger.error(f"Telegram news error: {e}")
            return False

    def _send_webhook(self, message: str, news_list: List[dict]) -> bool:
        """Send via Webhook"""
        try:
            import requests

            config = self.notification_config.get("webhook", {})
            url = config.get("url", "")

            if not url:
                return False

            payload = {
                "type": "news",
                "text": message,
                "news": news_list,
                "timestamp": datetime.now().isoformat(),
            }

            resp = requests.post(url, json=payload, timeout=10)
            return resp.status_code < 400

        except Exception as e:
            logger.error(f"Webhook news error: {e}")
            return False
