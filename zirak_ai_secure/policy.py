from urllib.parse import urlsplit


OLLAMA_ENDPOINT = "http://127.0.0.1:11434"


class NetworkPolicyError(ValueError):
    pass


class StrictOfflinePolicy:
    """Allow the app's model traffic to one fixed loopback Ollama endpoint."""

    @staticmethod
    def endpoint() -> str:
        return OLLAMA_ENDPOINT

    @staticmethod
    def validate_endpoint(value: str) -> str:
        try:
            parsed = urlsplit(value)
            port = parsed.port
        except ValueError as error:
            raise NetworkPolicyError(
                "Secure Edition permits Ollama only at http://127.0.0.1:11434."
            ) from error
        if (
            parsed.scheme != "http"
            or parsed.hostname != "127.0.0.1"
            or port != 11434
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            raise NetworkPolicyError(
                "Secure Edition permits Ollama only at http://127.0.0.1:11434."
            )
        return OLLAMA_ENDPOINT
