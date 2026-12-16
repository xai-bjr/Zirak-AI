import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from zirak_ai.service_storage import ServiceStore


class ServiceStoreTests(unittest.TestCase):
    def test_cache_round_trip_expiry_and_history(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ServiceStore(Path(directory) / "services.sqlite3")
            entry = store.set_cache(
                "weather:taxila", {"temp": 21}, ttl=timedelta(minutes=5)
            )
            loaded = store.get_cache("weather:taxila")
            self.assertEqual(loaded.data, {"temp": 21})
            self.assertFalse(loaded.stale)
            self.assertEqual(entry.fetched_at, loaded.fetched_at)

            store.record_search("weather taxila", "Brave Search")
            self.assertEqual(store.list_searches()[0][0], "weather taxila")
            store.clear_cache()
            self.assertIsNone(store.get_cache("weather:taxila"))

    def test_invalid_values_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ServiceStore(Path(directory) / "services.sqlite3")
            with self.assertRaises(ValueError):
                store.set_cache(
                    "invalid",
                    {"bad": float("nan")},
                    ttl=timedelta(minutes=1),
                )
            with self.assertRaises(ValueError):
                store.list_searches(0)
            with self.assertRaises(ValueError):
                store.record_search(" ", "Brave Search")


if __name__ == "__main__":
    unittest.main()
