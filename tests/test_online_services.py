import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request

from zirak_ai.online_services import (
    BraveSearchProvider,
    LiveServiceHub,
    OpenMeteoProvider,
    ProviderError,
)
from zirak_ai.service_storage import ServiceStore


class FakeResponse:
    def __init__(self, payload):
        self.body = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit):
        return self.body


class OnlineServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.store = ServiceStore(Path(self.temporary.name) / "services.sqlite3")

    def tearDown(self):
        self.temporary.cleanup()

    def test_search_uses_secret_header_and_caches_results(self):
        provider = BraveSearchProvider("test-secret", self.store)
        payload = {
            "web": {
                "results": [
                    {
                        "title": "Official source",
                        "url": "https://example.test/page",
                        "description": "A provider result.",
                        "meta_url": {"hostname": "example.test"},
                    },
                    {"title": "Unsafe link", "url": "file:///private"},
                ]
            }
        }
        seen = []

        def fake_open(request, timeout):
            self.assertIsInstance(request, Request)
            self.assertEqual(request.get_header("X-subscription-token"), "test-secret")
            self.assertGreater(timeout, 0)
            seen.append(request.full_url)
            return FakeResponse(payload)

        with patch("zirak_ai.online_services.urlopen", side_effect=fake_open):
            result = provider.search("local AI")
            cached = provider.search("local AI")
        self.assertEqual(len(seen), 1)
        self.assertEqual(result["results"][0]["url"], "https://example.test/page")
        self.assertEqual(len(result["results"]), 1)
        self.assertFalse(cached["stale"])
        self.assertEqual(self.store.list_searches()[0][0], "local AI")

    def test_search_uses_expired_cache_only_as_stale_fallback(self):
        provider = BraveSearchProvider("test-secret", self.store)
        entry = self.store.set_cache(
            "brave:zirak:6",
            {"query": "Zirak", "results": [], "provider": "Brave Search"},
            timedelta(minutes=5),
        )
        with self.store._connect() as connection:
            connection.execute(
                "UPDATE service_cache SET expires_at = ? WHERE cache_key = ?",
                ((datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), entry.key),
            )
        with patch(
            "zirak_ai.online_services.urlopen",
            side_effect=OSError("network unavailable"),
        ):
            result = provider.search("Zirak")
        self.assertTrue(result["stale"])

    def test_weather_parses_provider_data_and_caches(self):
        provider = OpenMeteoProvider(self.store)
        geocoding = {
            "results": [
                {
                    "name": "Taxila",
                    "admin1": "Punjab",
                    "country": "Pakistan",
                    "latitude": 33.74,
                    "longitude": 72.79,
                }
            ]
        }
        forecast = {
            "timezone": "Asia/Karachi",
            "current": {
                "time": "2026-11-08T12:00",
                "temperature_2m": 22.0,
                "apparent_temperature": 21.0,
                "relative_humidity_2m": 42,
                "precipitation": 0.0,
                "weather_code": 1,
                "wind_speed_10m": 5.2,
            },
            "daily": {
                "time": ["2026-11-08", "2026-11-09"],
                "weather_code": [1, 61],
                "temperature_2m_max": [25, 22],
                "temperature_2m_min": [12, 13],
                "precipitation_probability_max": [0, 60],
                "sunrise": ["06:30", "06:31"],
                "sunset": ["17:10", "17:09"],
            },
            "hourly": {
                "time": ["2026-11-08T12:00", "2026-11-08T13:00"],
                "temperature_2m": [22, 23],
                "precipitation_probability": [0, 10],
                "weather_code": [1, 2],
            },
        }
        with patch(
            "zirak_ai.online_services.urlopen",
            side_effect=[FakeResponse(geocoding), FakeResponse(forecast)],
        ) as request:
            result = provider.forecast("Taxila", days=2)
            cached = provider.forecast("Taxila", days=2)
        self.assertEqual(request.call_count, 2)
        self.assertEqual(result["current"]["temperature_c"], 22.0)
        self.assertEqual(result["daily"][1]["condition"], "Light rain")
        self.assertEqual(result["hourly"][1]["temperature_c"], 23)
        self.assertFalse(cached["stale"])

    def test_missing_search_key_and_explicit_request_routing(self):
        provider = BraveSearchProvider("", self.store)
        with self.assertRaises(ProviderError):
            provider.search("latest news")
        hub = LiveServiceHub(self.store, search=provider)
        self.assertEqual(
            hub.classify("What is the weather tomorrow in Taxila?").payload["location"],
            "Taxila",
        )
        self.assertEqual(
            hub.classify("Search the web for Ollama security").payload["query"],
            "Ollama security",
        )
        self.assertEqual(
            hub.classify("Will it rain tomorrow?").payload["location"],
            "",
        )
        self.assertIsNone(hub.classify("Tell me about weather forecasting"))
        self.assertIn(
            "won't guess",
            hub.unsupported_live_request("Convert 100 USD to PKR"),
        )


if __name__ == "__main__":
    unittest.main()
