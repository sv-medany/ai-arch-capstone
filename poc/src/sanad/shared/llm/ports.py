"""What both services need from a model, without naming a vendor."""
from dataclasses import dataclass, field
from typing import Protocol


class ModelUnavailable(Exception):
    """A model host failed, timed out or returned something unusable."""


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict


@dataclass(frozen=True)
class ModelTurn:
    """Either some text for the user, or tools the model wants to run."""
    text: str = ""
    calls: list[ToolCall] = field(default_factory=list)


class ChatModel(Protocol):
    name: str

    def complete(self, system: str, user: str, schema: dict | None = None) -> str: ...
    def next_turn(self, messages: list[dict], tools: list[dict]) -> ModelTurn: ...


class Embedder(Protocol):
    name: str                                      # stored with every vector, so models are never mixed

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_question(self, text: str) -> list[float]: ...


class ModelFactory(Protocol):
    """Creates a matching family of models."""

    def embedder(self) -> Embedder: ...
    def chat_hosts(self) -> list[ChatModel]: ...
