"""Questions outside the store never reach the policy search, and weak matches are never used."""
import json

import pytest

from sanad.assistant.adapters.ranking.coverage import CoverageReranker
from sanad.assistant.adapters.vector.qdrant_index import QdrantIndex
from sanad.assistant.services.messages import FIXED
from sanad.assistant.bootstrap import build_services, with_policies
from sanad.assistant.domain.models import ChatContext, Chunk, PinnedFacts
from sanad.assistant.services.intent_router import IntentRouter
from sanad.assistant.services.retrieval_service import RetrievalService
from sanad.shared.config import Settings
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.llm.offline import HashEmbedder

SETTINGS = Settings(mode="offline")


class Model:
    name = "model"

    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    def complete(self, system, user, schema=None):
        self.calls += 1
        return self.reply


@pytest.mark.parametrize("question,roads", [
    ("Can I return headphones?", {"policy"}), ("How long does delivery take?", {"policy"}), ("كم مدة الضمان؟", {"policy"}),
    ("Where is order 1042?", {"order"}), ("Can I return order 1042?", {"order", "policy"}), ("hello", {"small_talk"})])
def test_clear_questions_never_need_the_model(question, roads):
    model = Model("unused")
    assert IntentRouter(LLMGateway([model])).choose(question, PinnedFacts()) == roads and model.calls == 0


@pytest.mark.parametrize("reply,road", [('{"road": "policy"}', "policy"), ('{"road": "out_of_scope"}', "out_of_scope"), ('{"road": "refund_now"}', "out_of_scope"), ("nonsense", "out_of_scope")])
def test_the_model_decides_only_unclear_questions(reply, road):
    assert IntentRouter(LLMGateway([Model(reply)])).choose("Do you wrap presents?", PinnedFacts()) == {road}


def test_an_outside_question_never_reaches_the_search():
    assistant = with_policies(build_services(SETTINGS), SETTINGS).assistant

    class NoSearch:
        def run(self, *args):
            raise AssertionError("the search was called")

    assistant.retrieve = NoSearch()
    reply = assistant.chat("What is the weather in Riyadh?", ChatContext("c1", "x", "2026-12-23"))
    assert reply.answer == FIXED["out_of_scope"][0] and reply.trace.roads == ["out_of_scope"]


def retrieval(minimum, embedder=None):
    embedder, index = embedder or HashEmbedder(), QdrantIndex()
    chunks = [Chunk("d#1", "Delivery time\nRiyadh 2 working days", "en", "2026-01-01", "9999-12-31"), Chunk("d#2", "Warranty\nCovers faults", "en", "2026-01-01", "9999-12-31")]
    index.go_live(index.build(chunks, embedder.embed_documents([c.text for c in chunks]), embedder.name))
    return RetrievalService(embedder, index, CoverageReranker(), minimum)


def test_weak_matches_are_dropped_even_if_a_question_gets_this_far():
    service = retrieval(0.5)
    assert service.run("What is the weather in Riyadh?", "en", "2026-12-23") == []
    assert [c.id for c in service.run("How long is delivery to Riyadh?", "en", "2026-12-23")] == ["d#1"]
    assert all(c.score >= 0.5 for c in service.run("delivery time", "en", "2026-12-23"))
    assert retrieval(1.01).run("delivery time", "en", "2026-12-23") == []


def test_the_vector_search_has_its_own_minimum():
    embedder = HashEmbedder()
    index = retrieval(0).index
    question = embedder.embed_question("delivery time")
    everything = index.nearest(question, "en", "2026-12-23", embedder.name, 20)
    strong = index.nearest(question, "en", "2026-12-23", embedder.name, 20, minimum=0.3)
    assert len(everything) == 2 and [c.id for c in strong] == ["d#1"]


def test_the_checks_file_is_valid():
    assert all(set(c) == {"question", "language", "must_find"} for c in json.loads((SETTINGS.policies.parent / "index_checks.json").read_text(encoding="utf-8")))
