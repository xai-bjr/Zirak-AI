import json
import re
import threading
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import (
    HTTPRedirectHandler,
    Request,
    ProxyHandler,
    build_opener,
    urlopen,
)

from PySide6.QtCore import QThread, Signal

from .editions import EditionId, Feature, get_edition


_MODEL_NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}\Z")
MAX_PULL_STATUS_BYTES = 16_000_000
MAX_PULL_STATUS_LINE_BYTES = 1_000_000


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def validate_ollama_model_name(model_name: str) -> str:
    if not isinstance(model_name, str):
        raise ValueError("Enter an Ollama model name, for example deepseek-r1:1.5b.")
    model_name = model_name.strip()
    if (
        not _MODEL_NAME_PATTERN.fullmatch(model_name)
        or model_name.endswith((".", "_", "-", "/", ":"))
        or "//" in model_name
        or "::" in model_name
        or any(part in {".", ".."} for part in model_name.split("/"))
    ):
        raise ValueError(
            "Model names may contain letters, numbers, '.', '_', '-', '/', and ':', "
            "and must be 1–200 characters."
        )
    return model_name


def format_model_pull_progress(event: dict[str, Any]) -> str:
    status = event.get("status")
    if not isinstance(status, str) or not status.strip():
        raise ValueError("Ollama returned a model-download update without a status.")
    status = status.strip()[:300]
    total = event.get("total")
    completed = event.get("completed")
    if type(total) is int and type(completed) is int and total > 0 and completed >= 0:
        percent = min(100, int(completed * 100 / total))
        return f"{status} · {percent}%"
    return status


class OllamaModelPullWorker(QThread):
    progress = Signal(str)
    model_pulled = Signal(str)
    failed = Signal(str)
    completed = Signal()

    def __init__(
        self,
        base_url: str,
        model_name: str,
        edition: EditionId | str,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.policy = get_edition(edition)
        self.policy.require(Feature.OLLAMA_MODEL_DOWNLOAD)
        if not isinstance(base_url, str):
            raise ValueError("Ollama address must be a valid HTTP or HTTPS URL.")
        self.base_url = base_url.rstrip("/")
        try:
            endpoint = urlsplit(self.base_url)
            endpoint.port
        except ValueError as error:
            raise ValueError("Ollama address must be a valid HTTP or HTTPS URL.") from error
        if (
            endpoint.scheme not in {"http", "https"}
            or not endpoint.hostname
            or endpoint.username is not None
            or endpoint.password is not None
            or endpoint.fragment
        ):
            raise ValueError("Ollama address must be a valid HTTP or HTTPS URL.")
        self._opener = (
            build_opener(ProxyHandler({}), _NoRedirectHandler())
            if self.policy.edition == EditionId.FREE
            else None
        )
        self.model_name = validate_ollama_model_name(model_name)
        self.task = "pull"
        self.is_cancelled = False
        self._stop_requested = threading.Event()
        self._response = None
        self._success = False

    def stop(self) -> None:
        self.is_cancelled = True
        self._stop_requested.set()
        response = self._response
        if response is not None:
            response.close()

    def run(self) -> None:
        total_bytes = 0
        buffer = bytearray()
        try:
            request = Request(
                f"{self.base_url}/api/pull",
                data=json.dumps(
                    {"name": self.model_name, "stream": True},
                    separators=(",", ":"),
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            response_context = (
                self._opener.open(request, timeout=60)
                if self._opener is not None
                else urlopen(request, timeout=60)
            )
            with response_context as response:
                self._response = response
                while not self._stop_requested.is_set():
                    line = response.readline(MAX_PULL_STATUS_LINE_BYTES + 1)
                    if not line:
                        break
                    total_bytes += len(line)
                    if total_bytes > MAX_PULL_STATUS_BYTES:
                        raise ValueError("Ollama sent too much model-download status data.")
                    if len(line) > MAX_PULL_STATUS_LINE_BYTES and not line.endswith(b"\n"):
                        raise ValueError("Ollama sent an oversized model-download update.")
                    buffer.extend(line)
                    if not line.endswith(b"\n"):
                        continue
                    self._handle_status_line(bytes(buffer))
                    buffer.clear()
                if buffer and not self._stop_requested.is_set():
                    self._handle_status_line(bytes(buffer))
            if self._stop_requested.is_set():
                return
            if not self._success:
                raise ValueError("Ollama ended the download without confirming success.")
            self.model_pulled.emit(self.model_name)
        except (HTTPError, URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            if not self._stop_requested.is_set():
                self.failed.emit(self._friendly_error(error))
        finally:
            self._response = None
            self.completed.emit()

    def _handle_status_line(self, line: bytes) -> None:
        if not line.strip():
            return
        event = json.loads(line.decode("utf-8"))
        if not isinstance(event, dict):
            raise ValueError("Ollama returned an invalid model-download update.")
        if event.get("error"):
            raise ValueError(str(event["error"])[:1000])
        self._success = event.get("status") == "success"
        self.progress.emit(format_model_pull_progress(event))

    @staticmethod
    def _friendly_error(error: Exception) -> str:
        if isinstance(error, HTTPError):
            detail = error.read(1000).decode("utf-8", errors="replace").strip()
            return detail or f"Ollama returned HTTP {error.code} while downloading the model."
        if isinstance(error, URLError):
            return (
                "Could not reach Ollama. Check that Ollama is running and that "
                "the configured model registry is accessible."
            )
        if isinstance(error, TimeoutError):
            return "Ollama stopped responding during the model download. Try again."
        return str(error)
