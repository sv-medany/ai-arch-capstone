import pytest

from sanad.assistant.adapters.ranking.coverage import CoverageReranker
from sanad.assistant.adapters.ranking.model_reranker import ModelReranker
from sanad.assistant.adapters.vector.qdrant_index import QdrantIndex
from sanad.assistant.domain.models import Chunk
from sanad.assistant.services.retrieval_service import RetrievalService
from sanad.shared.llm.cross_encoder import CrossEncoder
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.llm.offline import HashEmbedder


class FakeEncoder:
    """Stands in for the downloaded model: raw scores, which can be any number."""

    def __init__(self, *logits):
        self.logits, self.seen = logits, []

    def rerank(self, question, texts):
        self.seen = list(texts)
        return iter(self.logits[: len(self.seen)])


def model_reranker(encoder, **options):
    return ModelReranker(LLMGateway(rankers=[CrossEncoder("m", encoder)]), CoverageReranker(), **options)


def chunk(n):
    return Chunk(f"d#{n}", f"Delivery {n}\ndelivery takes {n} days", "en", "2026-01-01", "9999-12-31")


def test_raw_scores_become_zero_to_one():
    scores = model_reranker(FakeEncoder(8.0, 0.0, -8.0)).score("q", [chunk(n) for n in range(3)], [])
    assert scores == pytest.approx([1, 0.5, 0], abs=0.001)


def test_only_the_best_candidates_are_read():
    encoder = FakeEncoder(1.0, 1.0)
    assert model_reranker(encoder, limit=2).score("q", [chunk(n) for n in range(5)], [])[2:] == [0.0] * 3
    assert len(encoder.seen) == 2


@pytest.mark.parametrize("logits,expected", [((-5.0, 5.0), 1), ((-5.0, -5.0), 0)])
def test_the_cross_encoder_decides_the_order_and_what_is_dropped(logits, expected):
    embedder, index, chunks = HashEmbedder(), QdrantIndex(), [chunk(1), chunk(2)]
    index.go_live(index.build(chunks, embedder.embed_documents([c.text for c in chunks]), embedder.name))
    found = RetrievalService(embedder, index, model_reranker(FakeEncoder(*logits)), 0.5).run("delivery", "en", "2026-12-23")
    assert len(found) == expected


def test_word_coverage_works_without_a_model():
    chunks = [Chunk(n, t, "en", "2026-01-01", "9999-12-31") for n, t in [("A", "headphones 7 days"), ("B", "food")]]
    scores = CoverageReranker().score("headphones", chunks, chunks)
    assert scores[0] >= 0.5 > scores[1]


def test_a_broken_cross_encoder_falls_back():
    class Broken:
        def rerank(self, question, texts):
            raise RuntimeError("no model file")

    chunks = [chunk(1), chunk(2)]
    assert model_reranker(Broken()).score("delivery", chunks, chunks) == CoverageReranker().score("delivery", chunks, chunks)


def test_all_twenty_candidates_are_read():
    encoder, service = FakeEncoder(*[1.0] * 30), RetrievalService(HashEmbedder(), QdrantIndex(), CoverageReranker(), 0)
    model_reranker(encoder).score("q", [chunk(n) for n in range(30)], [])
    assert len(encoder.seen) == service.wide == 20


def test_a_broken_cross_encoder_is_left_alone_for_a_while():
    class Broken:
        calls = 0

        def rerank(self, question, texts):
            self.calls += 1
            raise RuntimeError("no model file")

    broken = Broken()
    ranker = model_reranker(broken)
    for _ in range(5):
        ranker.score("delivery", [chunk(1)], [chunk(1)])
    assert broken.calls == 3
