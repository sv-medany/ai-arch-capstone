import pytest

from sanad.assistant.adapters.ranking.coverage import CoverageReranker
from sanad.assistant.adapters.ranking.model import ModelReranker
from sanad.assistant.domain.models import Chunk
from sanad.shared.llm.gateway import LLMGateway

CHUNKS = [Chunk(n, t, "en", "2026-01-01", "9999-12-31") for n, t in [("A", "headphones 7 days"), ("B", "food")]]


class Grader:
    name = "grader"

    def __init__(self, reply):
        self.reply = reply

    def complete(self, system, user, schema=None):
        return self.reply


@pytest.mark.parametrize("reply,expected", [('{"grades": [9, 0]}', [0.9, 0.0]), ("nonsense", None), ('{"grades": [9]}', None)])
def test_unusable_grades_fall_back(reply, expected):
    reranker = ModelReranker(LLMGateway([Grader(reply)]), CoverageReranker())
    scores = reranker.score("headphones", CHUNKS, CHUNKS)
    assert scores == expected if expected else scores[0] >= reranker.minimum > scores[1]
