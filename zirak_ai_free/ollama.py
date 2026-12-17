import json

from PySide6.QtCore import QByteArray, QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import (
    QNetworkAccessManager,
    QNetworkProxy,
    QNetworkReply,
    QNetworkRequest,
)

from shared_core.editions import Feature, get_edition


OLLAMA_ENDPOINT = "http://127.0.0.1:11434"
MAX_REPLY_CHARS = 100_000
MAX_STREAM_BYTES = 4_000_000


def validate_free_endpoint(value: str) -> str:
    policy = get_edition("free")
    policy.require(Feature.LOCAL_OLLAMA)
    if value != OLLAMA_ENDPOINT:
        raise ValueError("Zirak AI Free connects only to local Ollama at 127.0.0.1:11434.")
    return OLLAMA_ENDPOINT


class FreeOllama(QObject):
    models_loaded = Signal(list)
    model_details_loaded = Signal(list)
    token_received = Signal(str)
    failed = Signal(str)
    finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.endpoint = validate_free_endpoint(OLLAMA_ENDPOINT)
        self.manager = QNetworkAccessManager(self)
        self.manager.setProxy(QNetworkProxy(QNetworkProxy.ProxyType.NoProxy))
        self.reply: QNetworkReply | None = None
        self.buffer = bytearray()
        self.total_bytes = 0
        self.total_chars = 0
        self.cancelled = False
        self.error: str | None = None
        self._models_request_active = False
        self._models_refresh_queued = False

    def load_models(self) -> None:
        if self.reply is not None:
            if self._models_request_active:
                self._models_refresh_queued = True
            return
        self._models_request_active = True
        request = QNetworkRequest(QUrl(f"{self.endpoint}/api/tags"))
        request.setTransferTimeout(5_000)
        self.reply = self.manager.get(request)
        self.reply.finished.connect(self._models_finished)

    def _models_finished(self) -> None:
        reply = self._take_reply()
        self._models_request_active = False
        try:
            if reply.error() != QNetworkReply.NetworkError.NoError:
                self.failed.emit("Start Ollama to see your locally installed models.")
                return
            try:
                payload = json.loads(bytes(reply.readAll()).decode("utf-8"))
                if not isinstance(payload, dict) or not isinstance(
                    payload.get("models", []), list
                ):
                    raise ValueError("Unexpected local Ollama model-list response.")
                models = [
                    model
                    for model in payload.get("models", [])
                    if isinstance(model, dict) and isinstance(model.get("name"), str)
                ]
                self.models_loaded.emit([model["name"] for model in models])
                self.model_details_loaded.emit(
                    [
                        {
                            "name": model["name"],
                            "size": model.get("size")
                            if type(model.get("size")) is int
                            else None,
                            "modified_at": model.get("modified_at")
                            if isinstance(model.get("modified_at"), str)
                            else "",
                        }
                        for model in models
                    ]
                )
            except (
                UnicodeDecodeError,
                json.JSONDecodeError,
                AttributeError,
                TypeError,
                ValueError,
            ) as error:
                self.failed.emit(f"Could not read the local Ollama model list: {error}")
        finally:
            if self._models_refresh_queued:
                self._models_refresh_queued = False
                QTimer.singleShot(0, self.load_models)

    def chat(self, model: str, messages: list[dict[str, str]]) -> None:
        if self.reply is not None:
            raise RuntimeError("An Ollama request is already in progress.")
        if not model or len(model) > 200:
            raise ValueError("Choose a local Ollama model.")
        if not isinstance(messages, list) or not messages or len(messages) > 20 or any(
            not isinstance(message, dict)
            or message.get("role") not in {"user", "assistant"}
            or not isinstance(message.get("content"), str)
            or len(message["content"]) > MAX_REPLY_CHARS
            for message in messages
        ):
            raise ValueError("Chat history is invalid or exceeds its size limit.")
        self.buffer.clear()
        self.total_bytes = 0
        self.total_chars = 0
        self.cancelled = False
        self.error = None
        request = QNetworkRequest(QUrl(f"{self.endpoint}/api/chat"))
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
                {"model": model, "messages": messages, "stream": True},
                ensure_ascii=False,
            ).encode("utf-8")
        )
        self.reply = self.manager.post(request, payload)
        self.reply.readyRead.connect(self._read_available)
        self.reply.finished.connect(self._chat_finished)

    def cancel(self) -> None:
        if self.reply is not None:
            self.cancelled = True
            self.reply.abort()

    def _read_available(self) -> None:
        if self.reply is None:
            return
        while True:
            chunk = bytes(self.reply.read(65_536))
            if not chunk:
                break
            self.total_bytes += len(chunk)
            if self.total_bytes > MAX_STREAM_BYTES:
                self._fail("Ollama response exceeded the 4 MB streaming limit.")
                return
            self.buffer.extend(chunk)
            if len(self.buffer) > 1_000_000 and b"\n" not in self.buffer:
                self._fail("Ollama sent an oversized response chunk.")
                return
            while b"\n" in self.buffer:
                line, _, rest = self.buffer.partition(b"\n")
                self.buffer = bytearray(rest)
                self._handle_line(line)
                if self.error:
                    return

    def _handle_line(self, line: bytes) -> None:
        if not line.strip() or self.error:
            return
        try:
            chunk = json.loads(line.decode("utf-8"))
            if not isinstance(chunk, dict):
                raise ValueError("Unexpected response shape.")
            if chunk.get("error"):
                self._fail(str(chunk["error"])[:1000])
                return
            message = chunk.get("message", {})
            if not isinstance(message, dict):
                raise ValueError("Unexpected message shape.")
            content = message.get("content", "")
            if not isinstance(content, str):
                raise ValueError("Unexpected response content.")
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self._fail(f"Invalid response from local Ollama: {error}")
            return

        if content:
            remaining = MAX_REPLY_CHARS - self.total_chars
            emitted = content[:remaining]
            self.total_chars += len(emitted)
            if emitted:
                self.token_received.emit(emitted)
            if len(emitted) < len(content):
                self._fail("Ollama response exceeded the 100,000-character limit.")

    def _fail(self, message: str) -> None:
        if self.error is not None:
            return
        self.error = message
        self.failed.emit(message)
        self.cancel()

    def _chat_finished(self) -> None:
        self._read_available()
        if self.buffer.strip() and self.error is None:
            self._handle_line(bytes(self.buffer))
        reply = self._take_reply()
        if (
            self.error is None
            and not self.cancelled
            and reply.error() != QNetworkReply.NetworkError.NoError
        ):
            self.failed.emit(reply.errorString())
        self.buffer.clear()
        self.finished.emit()

    def _take_reply(self) -> QNetworkReply:
        reply = self.reply
        if reply is None:
            raise RuntimeError("No Ollama request is active.")
        self.reply = None
        reply.deleteLater()
        return reply
