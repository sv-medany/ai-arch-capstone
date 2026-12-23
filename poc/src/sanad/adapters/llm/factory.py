"""Abstract factory: one factory per provider, chosen by name.

To add a provider, write its factory and register it. Nothing else changes.
"""
from collections.abc import Callable

from ...config import Settings
from ...domain.ports import ChatModel, Embedder, ModelFactory, Reranker
from .offline import CoverageReranker, HashEmbedder
from .ollama import OllamaChat, OllamaClient, OllamaEmbedder, OllamaReranker


class OllamaFactory:
    def __init__(self, settings: Settings):
        self.settings, self.client = settings, OllamaClient(settings.ollama_url)

    def _chat(self, client: OllamaClient) -> OllamaChat:
        return OllamaChat(client, self.settings.chat_model)

    def embedder(self) -> Embedder:
        return OllamaEmbedder(self.client, self.settings.embedding_model)

    def reranker(self) -> Reranker:
        return OllamaReranker(self._chat(self.client), backup=CoverageReranker())

    def chat_hosts(self) -> list[ChatModel]:
        """The same model on every host, in the order the gateway should try them."""
        hosts = [self.client] + ([OllamaClient(self.settings.fallback_url)] if self.settings.fallback_url else [])
        return [self._chat(host) for host in hosts]


class OfflineFactory:
    def __init__(self, settings: Settings):
        self.settings = settings

    def embedder(self) -> Embedder:
        return HashEmbedder()

    def reranker(self) -> Reranker:
        return CoverageReranker()

    def chat_hosts(self) -> list[ChatModel]:
        return []                              # no model: customers see the policy text


FACTORIES: dict[str, Callable[[Settings], ModelFactory]] = {"ollama": OllamaFactory, "offline": OfflineFactory}


def model_factory(settings: Settings) -> ModelFactory:
    if settings.mode not in FACTORIES:
        raise ValueError(f"SANAD_MODE must be one of {', '.join(FACTORIES)}, not {settings.mode!r}")
    return FACTORIES[settings.mode](settings)
