#!/usr/bin/env python3
"""
Quick test script for Silver Sentry Monitor
"""

import sys
import os

# Add sentinel to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging
from data_fetcher import FundMonitor, DataFetcher
from notifier import NotificationManager
from database import DataStore

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)


def test_data_fetcher():
    """Test data fetching"""
    print("\n=== Testing Data Fetcher ===")

    fetcher = DataFetcher({"data_source": {"provider": "eastmoney"}})

    # Test single fund
    print("\nTesting single fund fetch (161226):")
    data = fetcher.get_fund_price("161226")
    if data:
        print(f"  Name: {data.name}")
        print(f"  Price: {data.price:.4f}")
        print(f"  NAV: {data.nav:.4f}")
        print(f"  Premium: {data.premium:.2f}%")
        print(f"  Source: {data.source}")
    else:
        print("  Failed to fetch data")

    # Test multiple funds
    print("\nTesting multiple funds:")
    results = fetcher.get_multiple_funds(["161226", "159934", "159867"])
    for code, data in results.items():
        print(f"  {code}: {data.name} - Premium: {data.premium:.2f}%")


def test_monitor():
    """Test monitoring logic"""
    print("\n=== Testing Monitor ===")

    monitor = FundMonitor("config.json")
    alerts = monitor.check_funds()

    if alerts:
        print(f"Found {len(alerts)} alerts:")
        for alert in alerts:
            print(f"  {alert['message']}")
    else:
        print("All funds within normal range")


def test_notification():
    """Test notification (without sending)"""
    print("\n=== Testing Notification ===")

    import json

    with open("config.json") as f:
        config = json.load(f)

    notifier = NotificationManager(config)

    # Test message formatting
    test_alerts = [
        {
            "type": "high",
            "code": "161226",
            "name": "Test Fund",
            "premium": 16.5,
            "price": 1.5,
            "nav": 1.29,
        }
    ]

    message = notifier._format_message(test_alerts)
    print("Formatted message:")
    print(message)


def test_database():
    """Test database"""
    print("\n=== Testing Database ===")

    try:
        store = DataStore("test.db")

        # Save test data
        store.save_fund_price("161226", "Test Fund", 1.5, 1.3, 15.38, "test")
        print("Saved test price")

        # Query
        latest = store.get_latest_price("161226")
        if latest:
            print(
                f"Retrieved: Price={latest['price']}, Premium={latest['premium']:.2f}%"
            )

        print("Database test passed")

        # Clean up
        import os

        os.remove("test.db")
        print("Cleaned up test database")

    except Exception as e:
        print(f"Database test failed: {e}")


def main():
    print("Silver Sentry Monitor - Quick Test")
    print("=" * 40)

    # Change to script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    # Run tests
    test_data_fetcher()
    test_monitor()
    test_notification()
    test_database()

    print("\n" + "=" * 40)
    print("All tests completed!")


if __name__ == "__main__":
    main()
