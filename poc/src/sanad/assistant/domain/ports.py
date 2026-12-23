"""What the application needs, without saying who provides it."""
from abc import ABC, abstractmethod
from typing import Protocol

from .models import Chunk, Order


class IndexUnavailable(Exception):
    """The vector index did not answer."""


class VectorIndex(Protocol):
    """Reads use the live index unless a name is given."""

    def build(self, chunks: list[Chunk], vectors: list[list[float]], model: str) -> str: ...
    def go_live(self, name: str) -> None: ...
    def discard(self, name: str) -> None: ...
    def known_vectors(self, model: str) -> dict[str, list[float]]: ...
    def nearest(self, vector: list[float], language: str, date: str, model: str, limit: int, name: str | None = None, minimum: float = 0.0) -> list[Chunk]: ...
    def in_force(self, language: str, date: str, name: str | None = None) -> list[Chunk]: ...


class PolicyStore(Protocol):
    """The folder where the Policy Team puts its documents."""

    def documents(self) -> dict[str, str]: ...


class Reranker(ABC):
    """Scores from 0 to 1, so one minimum works for every re-ranker."""
    name: str

    @abstractmethod
    def score(self, question: str, chunks: list[Chunk], corpus: list[Chunk]) -> list[float]: ...


class OrderReader(Protocol):
    """Read-only by design: there is no method that changes an order."""

    def get_order(self, order_id: str, customer_id: str) -> Order | None: ...
