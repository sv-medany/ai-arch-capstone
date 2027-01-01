"""Re-ranking with a model, reached through the LLM Gateway like every other model."""
import logging

from ....shared.llm.gateway import LLMGateway
from ....shared.llm.ports import ModelUnavailable
from ...domain.models import Chunk
from ...domain.ports import Reranker


class ModelReranker(Reranker):
    minimum = 0.15                                  # measured: right clauses score 0.19 or more, unrelated questions about 0

    def __init__(self, gateway: LLMGateway, backup: Reranker, limit: int = 20):
        self.gateway, self.backup, self.limit, self.name = gateway, backup, limit, gateway.rankers[0].name

    def score(self, question: str, chunks: list[Chunk], corpus: list[Chunk]) -> list[float]:
        top = chunks[: self.limit]
        try:
            return self.gateway.score(question, [c.text for c in top]) + [0.0] * (len(chunks) - len(top))
        except ModelUnavailable as problem:                                     # search must keep working
            logging.getLogger(__name__).warning("using the simple scorer: %s", problem)
            return self.backup.score(question, chunks, corpus)
