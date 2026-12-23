from typing import Protocol

from .models import Product, Session


class Catalogue(Protocol):
    """Read-only, and always limited to one category."""

    def search(self, category: str, words: str) -> list[Product]: ...
    def get(self, category: str, skus: list[str]) -> list[Product]: ...


class AudienceCounter(Protocol):
    """Returns numbers, never names."""

    def segments(self) -> list[str]: ...
    def count(self, segment: str) -> int: ...


class ManagerDirectory(Protocol):
    def category_of(self, manager_id: str) -> str | None: ...


class SessionRepository(Protocol):
    def get(self, session_id: str) -> Session | None: ...
    def save(self, session: Session) -> None: ...
