import json

import httpx
import pytest

from sanad.adapters.llm.factory import model_factory
from sanad.adapters.llm.offline import CoverageReranker
from sanad.adapters.llm.ollama import OllamaChat, OllamaClient, OllamaEmbedder, OllamaReranker
from sanad.application.gateway import LLMGateway
from sanad.config import Settings
from sanad.domain.models import Chunk
from sanad.domain.ports import ModelUnavailable

CHUNKS = [Chunk(n, t, "en", "2026-01-01", "9999-12-31") for n, t in [("A", "headphones 7 days"), ("B", "food")]]


class Host:
    def __init__(self, name, works):
        self.name, self.works, self.calls, self.last = name, works, 0, ""

    def complete(self, system, user):
        self.calls, self.last = self.calls + 1, user
        if not self.works:
            raise ModelUnavailable
        return "ok"


def ollama(reply):
    return OllamaClient("http://test", transport=httpx.MockTransport(reply))


def test_failover_and_circuit_breaker():
    first, second, now = Host("first", False), Host("second", True), [0.0]
    gateway = LLMGateway([first, second], clock=lambda: now[0])
    assert [gateway.complete("s", "call 0551234567")[1] for _ in range(5)] == ["second"] * 5
    assert first.calls == 3                       # after three failures it is left alone
    assert "0551234567" not in second.last        # masked again before leaving
    now[0], first.works = 61, True
    assert gateway.complete("s", "u")[1] == "first"


def test_every_host_down():
    with pytest.raises(ModelUnavailable):
        LLMGateway([Host("only", False)]).complete("s", "u")


def test_ollama_chat_and_embeddings():
    def reply(request):
        body = json.loads(request.content)
        if request.url.path == "/api/embed":
            return httpx.Response(200, json={"embeddings": [[1.0, 0.0]] * len(body["input"])})
        assert body["think"] is False and body["stream"] is False
        return httpx.Response(200, json={"message": {"content": " hello "}})
    assert OllamaChat(ollama(reply), "m").complete("s", "u") == "hello"
    assert OllamaEmbedder(ollama(reply), "e").embed_documents(["a", "b"]) == [[1.0, 0.0]] * 2


@pytest.mark.parametrize("response", [httpx.Response(500), httpx.Response(200, text="not json"), httpx.Response(200, json={})])
def test_bad_ollama_replies_become_model_unavailable(response):
    with pytest.raises(ModelUnavailable):
        OllamaChat(ollama(lambda _: response), "m").complete("s", "u")


@pytest.mark.parametrize("content,expected", [('{"grades": [9, 0]}', [0.9, 0.0]), ("nonsense", None), ('{"grades": [9]}', None)])
def test_reranker_falls_back_when_grades_are_unusable(content, expected):
    chat = OllamaChat(ollama(lambda _: httpx.Response(200, json={"message": {"content": content}})), "m")
    reranker = OllamaReranker(chat, CoverageReranker())
    scores = reranker.score("headphones", CHUNKS, CHUNKS)
    assert scores == expected if expected else scores[0] >= reranker.minimum > scores[1]


def test_factory_builds_the_family_for_each_mode():
    assert model_factory(Settings(mode="offline")).chat_hosts() == []
    hosts = model_factory(Settings(mode="ollama", fallback_url="http://second")).chat_hosts()
    assert len(hosts) == 2 and hosts[0].model == hosts[1].model


def test_factory_rejects_an_unknown_mode():
    with pytest.raises(ValueError):
        model_factory(Settings(mode="cloud"))
