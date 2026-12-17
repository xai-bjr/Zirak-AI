import pytest
from PySide6.QtCore import QCoreApplication

from shared_core.editions import (
    EditionConfigurationError,
    EditionId,
    Feature,
    FeatureUnavailableError,
    get_edition,
    supported_editions,
)
from zirak_ai_free.ollama import OLLAMA_ENDPOINT, FreeOllama, validate_free_endpoint
from zirak_ai.online_services import LiveServiceHub
from zirak_ai.service_storage import ServiceStore
from zirak_ai.storage import ChatStore


def test_registry_has_distinct_fixed_validated_editions():
    policies = supported_editions()
    assert {policy.edition for policy in policies} == set(EditionId)
    assert not get_edition("professional").allows(Feature.ONLINE_SEARCH)
    assert not get_edition("free").allows(Feature.ONLINE_SEARCH)
    assert get_edition("secure").allows(Feature.STRICT_OFFLINE)
    assert not get_edition("secure").allows(Feature.ONLINE_SEARCH)
    assert not get_edition("enterprise").allows(Feature.CENTRAL_ADMINISTRATION)
    with pytest.raises(EditionConfigurationError):
        get_edition("unknown-edition")
    with pytest.raises(EditionConfigurationError, match="user-editable"):
        get_edition("free").from_untrusted_mapping(
            {"edition": "free", "online_search": True}
        )


def test_online_service_registry_enforces_edition_policy(tmp_path):
    free = LiveServiceHub(
        store=ServiceStore(tmp_path / "free-services.sqlite3"),
        edition=EditionId.FREE,
    )
    assert free.classify("Search the web for current weather") is None
    assert free.registry.describe() == []
    with pytest.raises(FeatureUnavailableError):
        free.execute("web_search", {"query": "private text"})

    professional = LiveServiceHub(
        store=ServiceStore(tmp_path / "professional-services.sqlite3"),
        edition=EditionId.PROFESSIONAL,
    )
    assert professional.registry.describe() == []
    with pytest.raises(FeatureUnavailableError):
        professional.execute("web_search", {"query": "private text"})

    secure = LiveServiceHub(
        store=ServiceStore(tmp_path / "secure-services.sqlite3"),
        edition=EditionId.SECURE,
    )
    assert secure.classify("What is the current weather in Kabul?") is None
    assert secure.registry.describe() == []


def test_product_data_directories_do_not_overlap(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    free = ChatStore(product_name="Zirak AI Free")
    professional = ChatStore(product_name="Zirak AI Professional")
    assert free.path != professional.path
    assert free.data_directory.name == "Zirak AI Free"
    assert professional.data_directory.name == "Zirak AI Professional"
    assert get_edition("enterprise").available_for_build is False

    free_services = ServiceStore(product_name="Zirak AI Free")
    pro_services = ServiceStore(product_name="Zirak AI Professional")
    assert free_services.path != pro_services.path
    assert free_services.path.parent.name == "Zirak AI Free"
    assert pro_services.path.parent.name == "Zirak AI Professional"


def test_free_network_client_is_loopback_only_and_does_not_use_proxy():
    app = QCoreApplication.instance() or QCoreApplication([])
    assert validate_free_endpoint(OLLAMA_ENDPOINT) == OLLAMA_ENDPOINT
    with pytest.raises(ValueError):
        validate_free_endpoint("https://remote.example/api")
    client = FreeOllama()
    assert client.manager.proxy().type().name == "NoProxy"
    assert app is not None
