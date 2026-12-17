import json

from PySide6.QtCore import QCoreApplication
from PySide6.QtNetwork import QNetworkReply
from PySide6.QtTest import QSignalSpy

from zirak_ai_free.ollama import FreeOllama


class _FakeReply:
    @staticmethod
    def error():
        return QNetworkReply.NetworkError.NoError

    @staticmethod
    def readAll():
        return json.dumps(
            {
                "models": [
                    {
                        "name": "qwen2.5:1.5b",
                        "size": 1_500_000_000,
                        "modified_at": "2026-12-17T09:00:00Z",
                    },
                    {"name": "custom-model", "size": "unknown"},
                    {"size": 987},
                    "invalid-entry",
                ]
            }
        ).encode()


def test_ollama_model_inventory_emits_names_and_safe_size_metadata(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    client = FreeOllama()
    monkeypatch.setattr(client, "_take_reply", lambda: _FakeReply())
    names_spy = QSignalSpy(client.models_loaded)
    details_spy = QSignalSpy(client.model_details_loaded)

    client._models_finished()

    assert names_spy.count() == 1
    assert names_spy.at(0)[0] == ["qwen2.5:1.5b", "custom-model"]
    assert details_spy.count() == 1
    assert details_spy.at(0)[0] == [
        {
            "name": "qwen2.5:1.5b",
            "size": 1_500_000_000,
            "modified_at": "2026-12-17T09:00:00Z",
        },
        {"name": "custom-model", "size": None, "modified_at": ""},
    ]
    assert app is not None


def test_ollama_rejects_malformed_model_inventory(monkeypatch):
    class MalformedReply(_FakeReply):
        @staticmethod
        def readAll():
            return b'{"models": 5}'

    client = FreeOllama()
    monkeypatch.setattr(client, "_take_reply", lambda: MalformedReply())
    failures = QSignalSpy(client.failed)

    client._models_finished()

    assert failures.count() == 1
    assert "Unexpected local Ollama model-list response" in failures.at(0)[0]
