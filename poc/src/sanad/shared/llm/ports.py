"""What both services need from a model, without naming a vendor."""
from typing import Protocol

from .models import Message, ModelTurn, ToolSpec


class ModelUnavailable(Exception):
    """A model host failed, timed out or returned something unusable."""


class ChatModel(Protocol):
    name: str

    def complete(self, system: str, user: str, schema: dict | None = None) -> str: ...
    def next_turn(self, messages: list[Message], tools: list[ToolSpec]) -> ModelTurn: ...


class Embedder(Protocol):
    name: str                                      # stored with every vector, so models are never mixed
    minimum_similarity: float                      # results below this are not candidates

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_question(self, text: str) -> list[float]: ...


class ModelFactory(Protocol):
    """Creates a matching family of models."""

    def embedder(self) -> Embedder: ...
    def chat_hosts(self) -> list[ChatModel]: ...
