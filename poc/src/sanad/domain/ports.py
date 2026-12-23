"""Ports: what the application needs, without saying who provides it.

Swapping Ollama for Groq, or SQLite for PostgreSQL, means writing one new adapter.
"""
from typing import Protocol

from .models import Chunk, Order


class ModelUnavailable(Exception):
    """A model host failed, timed out or returned something unusable."""


class Embedder(Protocol):
    name: str                                      # stored with every vector, so models are never mixed

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_question(self, text: str) -> list[float]: ...


class VectorIndex(Protocol):
    def replace_all(self, chunks: list[Chunk], vectors: list[list[float]], model: str) -> None: ...
    def nearest(self, vector: list[float], language: str, date: str, model: str, limit: int) -> list[Chunk]: ...
    def in_force(self, language: str, date: str) -> list[Chunk]: ...


class Reranker(Protocol):
    minimum: float                                 # below this score, a chunk is not relevant

    def score(self, question: str, chunks: list[Chunk], corpus: list[Chunk]) -> list[float]: ...


class ChatModel(Protocol):
    name: str

    def complete(self, system: str, user: str) -> str: ...


class OrderReader(Protocol):
    """Read-only by design: there is no method that changes an order."""

    def get_order(self, order_id: str, customer_id: str) -> Order | None: ...


class TurnRepository(Protocol):
    def add(self, conversation: str, customer_id: str, question: str, answer: str) -> None: ...
    def latest(self, conversation: str, customer_id: str, limit: int) -> list[tuple[str, str]]: ...
    def questions_before_latest(self, conversation: str, customer_id: str, limit: int) -> list[str]: ...
    def delete_customer(self, customer_id: str) -> None: ...


class ConversationRepository(Protocol):
    def get(self, conversation: str, customer_id: str) -> tuple[dict, str]: ...
    def save(self, conversation: str, customer_id: str, pinned: dict, summary: str) -> None: ...
    def delete_customer(self, customer_id: str) -> None: ...


class ModelFactory(Protocol):
    """Creates a matching family of models: they are always used together."""

    def embedder(self) -> Embedder: ...
    def reranker(self) -> Reranker: ...
    def chat_hosts(self) -> list[ChatModel]: ...
