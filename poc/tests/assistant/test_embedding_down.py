"""When the embedding model is down, customers still get the policy text."""
import pytest

from sanad.assistant.bootstrap import build_services, with_policies
from sanad.assistant.domain.models import ChatContext
from sanad.campaigns.bootstrap import build_campaigns
from sanad.quality.bootstrap import EVALS
from sanad.quality.services.evaluation_service import EvaluationService
from sanad.shared.config import Settings
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.llm.offline import HashEmbedder
from sanad.shared.llm.ports import ModelUnavailable


class Down(HashEmbedder):
    def embed_question(self, text):
        raise ModelUnavailable("connection refused")


class ChatDown:
    name = "chat model"

    def complete(self, system, user, schema=None):
        raise ModelUnavailable("connection refused")


@pytest.fixture
def services():
    settings = Settings(mode="offline")
    services = with_policies(build_services(settings), settings)
    services.assistant.retrieve.embedder = Down()
    services.assistant.gateway = LLMGateway([ChatDown()])
    return services


@pytest.mark.parametrize("question,clause,says", [
    ("Can I return order 1044?", "returns-en-v2#3", "2026-12-27"),
    ("How long do I have to return headphones?", "returns-en-v2#3", "7 days"),
    ("كم مدة إرجاع السماعات؟", "returns-ar-v2#3", "7")])
def test_every_model_down_still_shows_the_policy(services, question, clause, says):
    reply = services.assistant.chat(question, ChatContext("c1", question, "2026-12-23"))
    assert clause in reply.answer and says in reply.answer


def test_an_unrelated_question_is_still_not_answered(services):
    assert services.assistant.retrieve.run("who won the football match", "en", "2026-12-23") == []


def test_a_new_index_is_never_tested_without_the_model(services):
    retrieve = services.ingestion.retrieval
    retrieve.embedder = Down()
    name = services.ingestion.index.build(retrieve.index.in_force("en", "2026-12-23"), [[1.0] * 512] * len(retrieve.index.in_force("en", "2026-12-23")), "m")
    with pytest.raises(ModelUnavailable):
        retrieve.run("headphones", "en", "2026-12-23", name)


def test_the_release_gate_notices_a_dead_model(services):
    evaluation = EvaluationService(services, build_campaigns(Settings(mode="offline")), EVALS)
    with pytest.raises(ModelUnavailable):
        evaluation.scores(list(evaluation.run()))
