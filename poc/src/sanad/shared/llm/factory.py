"""One factory per model provider, chosen by name."""
from collections.abc import Callable

from ..config import Settings
from .cross_encoder import CrossEncoder
from .gateway import LLMGateway
from .offline import HashEmbedder
from .ollama import OllamaChat, OllamaClient, OllamaEmbedder
from .ports import ChatModel, Embedder, ModelFactory, RelevanceModel


class OllamaFactory(ModelFactory):
    def __init__(self, settings: Settings):
        self.settings = settings

    def embedders(self) -> list[Embedder]:
        return [OllamaEmbedder(client, self.settings.embedding_model, self.settings.minimum_similarity) for client in self._clients()]

    def chat_hosts(self) -> list[ChatModel]:
        return [OllamaChat(client, self.settings.chat_model) for client in self._clients()]

    def rankers(self) -> list[RelevanceModel]:
        return [CrossEncoder(self.settings.reranker_model)]

    def _clients(self) -> list[OllamaClient]:
        """The same models on every host, in the order the gateway should try them."""
        return [OllamaClient(url, self.settings.model_timeout) for url in (self.settings.ollama_url, self.settings.fallback_url) if url]


class OfflineFactory(ModelFactory):
    def __init__(self, settings: Settings):
        self.settings = settings

    def embedders(self) -> list[Embedder]:
        return [HashEmbedder()]

    def chat_hosts(self) -> list[ChatModel]:
        return []                              # each service has its own way to work without a model

    def rankers(self) -> list[RelevanceModel]:
        return []


# To add a provider, write its factory and add it here.
FACTORIES: dict[str, Callable[[Settings], ModelFactory]] = {"ollama": OllamaFactory, "offline": OfflineFactory}


def model_factory(settings: Settings) -> ModelFactory:
    if settings.mode not in FACTORIES:
        raise ValueError(f"SANAD_MODE must be one of {', '.join(FACTORIES)}, not {settings.mode!r}")
    return FACTORIES[settings.mode](settings)


def build_gateway(settings: Settings) -> LLMGateway:
    models = model_factory(settings)
    return LLMGateway(models.chat_hosts(), models.embedders(), models.rankers())
