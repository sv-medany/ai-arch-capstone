"""The model when the gateway has one, otherwise the simple scorer."""
from ....shared.llm.gateway import LLMGateway
from ...domain.ports import Reranker
from .coverage import CoverageReranker
from .model_reranker import ModelReranker


def reranker(gateway: LLMGateway) -> Reranker:
    return ModelReranker(gateway, CoverageReranker()) if gateway.rankers else CoverageReranker()
