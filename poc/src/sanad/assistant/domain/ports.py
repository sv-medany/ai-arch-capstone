"""What the application needs, without saying who provides it."""
from typing import Protocol

from .models import Chunk, Order


class VectorIndex(Protocol):
    def replace_all(self, chunks: list[Chunk], vectors: list[list[float]], model: str) -> None: ...
    def nearest(self, vector: list[float], language: str, date: str, model: str, limit: int) -> list[Chunk]: ...
    def in_force(self, language: str, date: str) -> list[Chunk]: ...


class Reranker(Protocol):
    minimum: float                                 # below this score, a chunk is not relevant

    def score(self, question: str, chunks: list[Chunk], corpus: list[Chunk]) -> list[float]: ...


class OrderReader(Protocol):
    """Read-only by design: there is no method that changes an order."""

    def get_order(self, order_id: str, customer_id: str) -> Order | None: ...
