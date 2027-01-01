"""LLM Gateway: the only way to reach a model that writes, embeds or ranks. Tries hosts in order and skips a sick one."""
import time
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import TypeVar

from ..security.guards import mask
from .models import Completion, Message, ModelTurn, ToolSpec
from .ports import ChatModel, Embedder, ModelUnavailable, RelevanceModel

H, T = TypeVar("H"), TypeVar("T")


class LLMGateway:
    def __init__(self, hosts: Sequence[ChatModel] = (), embedders: Sequence[Embedder] = (), rankers: Sequence[RelevanceModel] = (),
                 max_failures: int = 3, rest_seconds: float = 60, clock: Callable[[], float] = time.monotonic):
        if len({e.name for e in embedders}) > 1:
            raise ValueError("every embedding host must run the same model, or their vectors can't be compared")
        self.hosts, self.embedders, self.rankers = hosts, embedders, rankers
        self.max_failures, self.rest_seconds, self.clock = max_failures, rest_seconds, clock
        self.failures: dict[int, int] = {}                     # by object, because two hosts may run the same model
        self.resting_until: dict[int, float] = {}

    def complete(self, system: str, user: str, schema: dict | None = None) -> Completion:
        return self._first_working(self.hosts, lambda host: Completion(host.complete(system, mask(user), schema), host.name))

    def next_turn(self, messages: list[Message], tools: list[ToolSpec]) -> ModelTurn:
        safe = [replace(m, content=mask(m.content)) for m in messages]
        return self._first_working(self.hosts, lambda host: host.next_turn(safe, tools))

    def embed_question(self, text: str) -> list[float]:
        return self._first_working(self.embedders, lambda host: host.embed_question(mask(text)))

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Policies are public, so they are embedded exactly as written."""
        return self._first_working(self.embedders, lambda host: host.embed_documents(texts))

    def score(self, question: str, texts: list[str]) -> list[float]:
        return self._first_working(self.rankers, lambda host: host.score(mask(question), texts))

    def _first_working(self, hosts: Sequence[H], ask: Callable[[H], T]) -> T:
        problems = []
        for host in hosts:
            if self.clock() < self.resting_until.get(id(host), 0):
                continue                                       # circuit open
            try:
                result = ask(host)
                self.failures[id(host)] = 0
                return result
            except ModelUnavailable as problem:
                problems.append(str(problem))
                self.failures[id(host)] = self.failures.get(id(host), 0) + 1
                if self.failures[id(host)] >= self.max_failures:
                    self.resting_until[id(host)] = self.clock() + self.rest_seconds
        raise ModelUnavailable("; ".join(filter(None, problems)) or "no model host is available")


class GatewayEmbedder(Embedder):
    """Lets search and ingestion use the gateway without knowing about it."""

    def __init__(self, gateway: LLMGateway):
        self.gateway, self.name, self.minimum_similarity = gateway, gateway.embedders[0].name, gateway.embedders[0].minimum_similarity

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.gateway.embed_documents(texts)

    def embed_question(self, text: str) -> list[float]:
        return self.gateway.embed_question(text)
