import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from PySide6.QtCore import QCoreApplication

from shared_core.editions import (
    EditionId,
    Feature,
    FeatureUnavailableError,
    get_edition,
)
from shared_core.ollama_models import (
    OllamaModelPullWorker,
    format_model_pull_progress,
    validate_ollama_model_name,
)
from shared_core import ollama_storage


def test_model_names_accept_common_tags_and_reject_command_input():
    assert validate_ollama_model_name("deepseek-r1:1.5b") == "deepseek-r1:1.5b"
    assert validate_ollama_model_name("hf.co/org/model:latest") == "hf.co/org/model:latest"
    for model_name in ("", "model name", "../model", "org/../model", "model;whoami", "model:"):
        with pytest.raises(ValueError):
            validate_ollama_model_name(model_name)


def test_pull_is_enabled_for_free_and_professional_but_not_secure():
    assert get_edition(EditionId.FREE).allows(Feature.OLLAMA_MODEL_DOWNLOAD)
    assert get_edition(EditionId.PROFESSIONAL).allows(Feature.OLLAMA_MODEL_DOWNLOAD)
    with pytest.raises(FeatureUnavailableError):
        OllamaModelPullWorker(
            "http://127.0.0.1:11434",
            "deepseek-r1:1.5b",
            EditionId.SECURE,
        )


def test_pull_progress_formats_byte_counts():
    assert format_model_pull_progress(
        {"status": "pulling model", "completed": 25, "total": 100}
    ) == "pulling model · 25%"
    assert format_model_pull_progress({"status": "verifying digest"}) == "verifying digest"
    with pytest.raises(ValueError, match="without a status"):
        format_model_pull_progress({})


def test_ollama_storage_folder_is_saved_for_future_server_processes(
    tmp_path, monkeypatch
):
    stored = []
    broadcast = []
    monkeypatch.setattr(ollama_storage, "_write_user_environment_variable", stored.append)
    monkeypatch.setattr(
        ollama_storage, "_broadcast_environment_change", lambda: broadcast.append(True)
    )
    monkeypatch.setattr(ollama_storage, "_read_user_environment_variable", lambda: None)
    monkeypatch.setenv(ollama_storage.ENVIRONMENT_VARIABLE, "previous-folder")
    selected_directory = tmp_path / "ollama-data" / "models"

    selected = ollama_storage.set_ollama_models_directory(selected_directory)

    assert selected == selected_directory.resolve()
    assert selected.is_dir()
    assert stored == ([str(selected)] if os.name == "nt" else [])
    assert broadcast == ([True] if os.name == "nt" else [])
    assert ollama_storage.current_ollama_models_directory() == selected
    assert ollama_storage.apply_current_ollama_models_directory() == selected


def test_ollama_storage_folder_must_be_absolute_and_a_directory(tmp_path):
    with pytest.raises(ValueError, match="absolute path"):
        ollama_storage.set_ollama_models_directory("models")

    not_a_directory = tmp_path / "file"
    not_a_directory.write_text("data", encoding="utf-8")
    with pytest.raises(ValueError, match="not a folder"):
        ollama_storage.set_ollama_models_directory(not_a_directory)


def test_pull_worker_posts_model_and_reads_streamed_status():
    app = QCoreApplication.instance() or QCoreApplication([])
    requests = []

    class PullHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(
                json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            for event in (
                {"status": "pulling manifest"},
                {"status": "downloading", "completed": 50, "total": 100},
                {"status": "success"},
            ):
                self.wfile.write(json.dumps(event).encode("utf-8") + b"\n")
                self.wfile.flush()

        def log_message(self, _format, *_args):
            return

    server = HTTPServer(("127.0.0.1", 0), PullHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    worker = OllamaModelPullWorker(
        f"http://127.0.0.1:{server.server_port}",
        "deepseek-r1:1.5b",
        EditionId.FREE,
    )
    progress = []
    pulled = []
    errors = []
    completed = []
    worker.progress.connect(progress.append)
    worker.model_pulled.connect(pulled.append)
    worker.failed.connect(errors.append)
    worker.completed.connect(lambda: completed.append(True))
    try:
        worker.run()
    finally:
        server.shutdown()
        thread.join(timeout=2)
        server.server_close()

    assert requests == [{"name": "deepseek-r1:1.5b", "stream": True}]
    assert progress == [
        "pulling manifest",
        "downloading · 50%",
        "success",
    ]
    assert pulled == ["deepseek-r1:1.5b"]
    assert errors == []
    assert completed == [True]
    assert app is not None
