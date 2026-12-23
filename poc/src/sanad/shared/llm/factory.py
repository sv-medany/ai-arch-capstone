"""Abstract factory: one factory per provider, chosen by name.

To add a provider, write its factory and register it. Nothing else changes.
"""
from collections.abc import Callable

from ..config import Settings
from .offline import HashEmbedder
from .ollama import OllamaChat, OllamaClient, OllamaEmbedder
from .ports import ChatModel, Embedder, ModelFactory


class OllamaFactory:
    def __init__(self, settings: Settings):
        self.settings = settings

    def embedder(self) -> Embedder:
        return OllamaEmbedder(OllamaClient(self.settings.ollama_url), self.settings.embedding_model)

    def chat_hosts(self) -> list[ChatModel]:
        """The same model on every host, in the order the gateway should try them."""
        urls = [url for url in (self.settings.ollama_url, self.settings.fallback_url) if url]
        return [OllamaChat(OllamaClient(url), self.settings.chat_model) for url in urls]


class OfflineFactory:
    def __init__(self, settings: Settings):
        self.settings = settings

    def embedder(self) -> Embedder:
        return HashEmbedder()

    def chat_hosts(self) -> list[ChatModel]:
        return []                              # each service has its own way to work without a model


FACTORIES: dict[str, Callable[[Settings], ModelFactory]] = {"ollama": OllamaFactory, "offline": OfflineFactory}


def model_factory(settings: Settings) -> ModelFactory:
    if settings.mode not in FACTORIES:
        raise ValueError(f"SANAD_MODE must be one of {', '.join(FACTORIES)}, not {settings.mode!r}")
    return FACTORIES[settings.mode](settings)
