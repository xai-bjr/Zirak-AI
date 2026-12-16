from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Final, Mapping


class EditionId(str, Enum):
    FREE = "free"
    PROFESSIONAL = "professional"
    SECURE = "secure"
    ENTERPRISE = "enterprise"


class Feature(str, Enum):
    BASIC_CHAT = "basic_chat"
    LOCAL_OLLAMA = "local_ollama"
    CONVERSATION_HISTORY = "conversation_history"
    BASIC_SETTINGS = "basic_settings"
    BASIC_THEMES = "basic_themes"
    BASIC_DOCUMENTS = "basic_documents"
    OLLAMA_MODEL_DOWNLOAD = "ollama_model_download"
    ADVANCED_CHAT = "advanced_chat"
    ADVANCED_DOCUMENTS = "advanced_documents"
    SPREADSHEET_GENERATION = "spreadsheet_generation"
    ADVANCED_WRITING = "advanced_writing"
    PRODUCTIVITY_TOOLS = "productivity_tools"
    NOTES_AND_KNOWLEDGE = "notes_and_knowledge"
    PROMPTS_AND_TEMPLATES = "prompts_and_templates"
    ONLINE_SEARCH = "online_search"
    WEATHER = "weather"
    CRICKET_DATA = "cricket_data"
    NEWS_RESEARCH = "news_research"
    CONTROLLED_BROWSER = "controlled_browser"
    ADVANCED_CUSTOMIZATION = "advanced_customization"
    ADVANCED_EXPORT = "advanced_export"
    STRICT_OFFLINE = "strict_offline"
    AUTHENTICATION = "authentication"
    ROLE_BASED_ACCESS = "role_based_access"
    ADMINISTRATION = "administration"
    ENCRYPTED_STORAGE = "encrypted_storage"
    SECURITY_AUDIT = "security_audit"
    SECURE_BACKUP = "secure_backup"
    NETWORK_ALLOWLIST = "network_allowlist"
    CUSTOM_DEPLOYMENT = "custom_deployment"
    CENTRAL_ADMINISTRATION = "central_administration"
    CUSTOM_BRANDING = "custom_branding"


class EditionConfigurationError(ValueError):
    pass


class FeatureUnavailableError(RuntimeError):
    pass


@dataclass(frozen=True)
class EditionPolicy:
    edition: EditionId
    product_name: str
    version: str
    enabled_features: frozenset[Feature]
    available_for_build: bool = True

    def allows(self, feature: Feature) -> bool:
        return feature in self.enabled_features

    def require(self, feature: Feature) -> None:
        if not self.allows(feature):
            raise FeatureUnavailableError(
                f"{feature.value} is not available in Zirak AI {self.product_name}."
            )

    @classmethod
    def from_untrusted_mapping(cls, _values: Mapping[str, object]) -> "EditionPolicy":
        raise EditionConfigurationError(
            "Edition entitlements cannot be loaded from user-editable configuration."
        )


_COMMON: Final = frozenset(
    {
        Feature.BASIC_CHAT,
        Feature.LOCAL_OLLAMA,
        Feature.CONVERSATION_HISTORY,
        Feature.BASIC_SETTINGS,
        Feature.BASIC_THEMES,
    }
)

_POLICIES: Final = MappingProxyType(
    {
        EditionId.FREE: EditionPolicy(
            EditionId.FREE,
            "Free",
            "0.1.0",
            _COMMON | {Feature.BASIC_DOCUMENTS, Feature.OLLAMA_MODEL_DOWNLOAD},
        ),
        EditionId.PROFESSIONAL: EditionPolicy(
            EditionId.PROFESSIONAL,
            "Professional",
            "2.0.0",
            _COMMON
            | {
                Feature.BASIC_DOCUMENTS,
                Feature.ADVANCED_CHAT,
                Feature.ADVANCED_DOCUMENTS,
                Feature.SPREADSHEET_GENERATION,
                Feature.ADVANCED_WRITING,
                Feature.PRODUCTIVITY_TOOLS,
                Feature.NOTES_AND_KNOWLEDGE,
                Feature.PROMPTS_AND_TEMPLATES,
                Feature.ONLINE_SEARCH,
                Feature.WEATHER,
                Feature.ADVANCED_CUSTOMIZATION,
                Feature.ADVANCED_EXPORT,
                Feature.OLLAMA_MODEL_DOWNLOAD,
            },
        ),
        EditionId.SECURE: EditionPolicy(
            EditionId.SECURE,
            "Secure",
            "0.1.0",
            frozenset(
                {
                    Feature.BASIC_CHAT,
                    Feature.LOCAL_OLLAMA,
                    Feature.CONVERSATION_HISTORY,
                    Feature.STRICT_OFFLINE,
                    Feature.AUTHENTICATION,
                    Feature.ROLE_BASED_ACCESS,
                    Feature.ADMINISTRATION,
                    Feature.ENCRYPTED_STORAGE,
                    Feature.SECURITY_AUDIT,
                }
            ),
        ),
        EditionId.ENTERPRISE: EditionPolicy(
            EditionId.ENTERPRISE,
            "Enterprise",
            "0.1.0",
            frozenset(),
            available_for_build=False,
        ),
    }
)


def get_edition(value: str | EditionId) -> EditionPolicy:
    try:
        edition = value if isinstance(value, EditionId) else EditionId(value)
    except (TypeError, ValueError) as error:
        raise EditionConfigurationError(f"Unknown Zirak AI edition: {value!r}.") from error
    return _POLICIES[edition]


def supported_editions() -> tuple[EditionPolicy, ...]:
    return tuple(_POLICIES[edition] for edition in EditionId)
