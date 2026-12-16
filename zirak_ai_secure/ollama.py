import json

from PySide6.QtCore import QByteArray, QObject, QUrl, Signal
from PySide6.QtNetwork import (
    QNetworkAccessManager,
    QNetworkProxy,
    QNetworkReply,
    QNetworkRequest,
)

from .policy import StrictOfflinePolicy


MAX_STREAM_LINE_BYTES = 1_000_000
MAX_STREAM_BYTES = 4_000_000
MAX_RESPONSE_CHARS = 100_000


class SecureOllamaClient(QObject):
    models_loaded = Signal(list)
    token_received = Signal(str)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._endpoint = StrictOfflinePolicy.validate_endpoint(
            StrictOfflinePolicy.endpoint()
        )
        self._manager = QNetworkAccessManager(self)
        self._manager.setProxy(QNetworkProxy(QNetworkProxy.ProxyType.NoProxy))
        self._reply: QNetworkReply | None = None
        self._buffer = bytearray()
        self._stream_error: str | None = None
        self._cancelled = False
        self._response_chars = 0
        self._stream_bytes = 0

    def load_models(self) -> None:
        if self._reply is not None:
            return
        request = QNetworkRequest(QUrl(f"{self._endpoint}/api/tags"))
        request.setTransferTimeout(5_000)
        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )
        self._reply = self._manager.get(request)
        self._reply.finished.connect(self._models_finished)

    def _models_finished(self) -> None:
        reply = self._take_reply()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            self.failed.emit(
                "Can't reach Ollama at 127.0.0.1:11434. Start Ollama and try again."
            )
            return
        try:
            payload = json.loads(bytes(reply.readAll()).decode("utf-8"))
            models = [
                item["name"]
                for item in payload.get("models", [])
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            ]
            self.models_loaded.emit(models)
        except (UnicodeDecodeError, json.JSONDecodeError, AttributeError) as error:
            self.failed.emit(f"Invalid model list from local Ollama: {error}")

    def chat(self, model: str, messages: list[dict[str, str]]) -> None:
        if self._reply is not None:
            raise RuntimeError("An Ollama request is already in progress.")
        if not model or len(model) > 200 or any(ord(char) < 32 for char in model):
            raise ValueError("Select a valid local Ollama model.")
        if not isinstance(messages, list) or len(messages) > 2000 or any(
            not isinstance(item, dict)
            or item.get("role") not in {"user", "assistant"}
            or not isinstance(item.get("content"), str)
            or len(item["content"]) > MAX_RESPONSE_CHARS
            for item in messages
        ):
            raise ValueError("Invalid chat message.")
        self._stream_error = None
        self._cancelled = False
        self._response_chars = 0
        self._stream_bytes = 0
        request = QNetworkRequest(QUrl(f"{self._endpoint}/api/chat"))
        request.setHeader(
            QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json"
        )
        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )
        request.setTransferTimeout(300_000)
        payload = QByteArray(
            json.dumps(
                {"model": model, "messages": messages[-20:], "stream": True},
                ensure_ascii=False,
            ).encode("utf-8")
        )
        self._buffer.clear()
        self._reply = self._manager.post(request, payload)
        self._reply.readyRead.connect(self._read_available)
        self._reply.finished.connect(self._chat_finished)

    def cancel(self) -> None:
        if self._reply is not None:
            self._cancelled = True
            self._reply.abort()

    def _read_available(self) -> None:
        if self._reply is None:
            return
        while True:
            data = bytes(self._reply.read(65_536))
            if not data:
                break
            self._stream_bytes += len(data)
            if self._stream_bytes > MAX_STREAM_BYTES:
                self._fail_stream("Local Ollama response exceeded the 4 MB limit.")
                return
            self._buffer.extend(data)
            if len(self._buffer) > MAX_STREAM_LINE_BYTES and b"\n" not in self._buffer:
                self._fail_stream("Local Ollama sent an oversized response chunk.")
                return
            self._process_buffer()
            if self._stream_error is not None:
                return

    def _process_buffer(self) -> None:
        while b"\n" in self._buffer:
            line, _, rest = self._buffer.partition(b"\n")
            self._buffer = bytearray(rest)
            self._handle_line(line)
            if self._stream_error is not None:
                return
        if len(self._buffer) > MAX_STREAM_LINE_BYTES:
            self._fail_stream("Local Ollama sent an oversized response chunk.")

    def _handle_line(self, line: bytes) -> None:
        if not line.strip() or self._stream_error is not None:
            return
        try:
            chunk = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            self._fail_stream(f"Invalid response from local Ollama: {error}")
            return
        if not isinstance(chunk, dict):
            self._fail_stream("Invalid response shape from local Ollama.")
            return
        if chunk.get("error"):
            self._fail_stream(str(chunk["error"])[:1000])
            return
        message = chunk.get("message", {})
        if not isinstance(message, dict):
            self._fail_stream("Invalid response shape from local Ollama.")
            return
        content = message.get("content", "")
        if isinstance(content, str) and content:
            remaining = MAX_RESPONSE_CHARS - self._response_chars
            if remaining <= 0:
                self._fail_stream("Local response exceeded the 100,000-character limit.")
                return
            emitted = content[:remaining]
            self._response_chars += len(emitted)
            self.token_received.emit(emitted)
            if len(emitted) < len(content):
                self._fail_stream("Local response exceeded the 100,000-character limit.")

    def _fail_stream(self, message: str) -> None:
        if self._stream_error is not None:
            return
        self._stream_error = message
        self.failed.emit(message)
        if self._reply is not None:
            self._reply.abort()

    def _chat_finished(self) -> None:
        self._read_available()
        if self._buffer.strip() and self._stream_error is None:
            self._handle_line(bytes(self._buffer))
        reply = self._take_reply()
        if (
            self._stream_error is None
            and not self._cancelled
            and reply.error() != QNetworkReply.NetworkError.NoError
        ):
            self.failed.emit(reply.errorString())
        self._buffer.clear()
        self.finished.emit()

    def _take_reply(self) -> QNetworkReply:
        reply = self._reply
        if reply is None:
            raise RuntimeError("No Ollama request is active.")
        self._reply = None
        reply.deleteLater()
        return reply
