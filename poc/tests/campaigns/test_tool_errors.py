"""What the agent gets when a tool refuses, is slow or breaks."""
import threading

import pytest

from sanad.campaigns.domain.models import Brief, Draft
from sanad.campaigns.domain.repositories import AudienceRepository, CatalogueRepository
from sanad.campaigns.services.tool_models import ToolContext, ToolError
from sanad.campaigns.services.tools import Toolbox, build_toolbox
from sanad.shared.llm.models import ToolCall
from sanad.shared.time_limit import TimeLimit


class Shop(CatalogueRepository, AudienceRepository):
    """A catalogue and audience that fail a number of times before they work."""

    def __init__(self, failures=0, wait=None):
        self.failures, self.wait, self.calls = failures, wait, 0

    def _answer(self, value):
        self.calls += 1
        if self.wait:
            self.wait.wait(5)
        if self.calls <= self.failures:
            raise ConnectionError("database gone")
        return value

    def search(self, category, words):
        return self._answer([])

    def get(self, category, skus):
        return self._answer([])

    def segments(self):
        return self._answer(["loyal"])

    def count(self, segment):
        return 10


def run(shop, name, arguments, context=None, seconds=2.0):
    box = Toolbox(list(build_toolbox(shop, shop).tools.values()), TimeLimit(seconds))
    return box.run(ToolCall(name, arguments), context or ToolContext("m1", "electronics", Brief(), None))


DRAFT = {"products": ["A"], "message_ar": "عرض", "message_en": "Offer"}


@pytest.mark.parametrize("name,arguments,error", [
    ("send", {}, ToolError.NOT_FOUND), ("find_products", {"category": "food"}, ToolError.INVALID_INPUT), ("count_audience", {"segment": "rich"}, ToolError.NOT_FOUND),
    ("update_brief", {"must_include": ["NOPE-1"]}, ToolError.NOT_FOUND), ("save_draft", DRAFT, ToolError.INVALID_INPUT)])
def test_every_refusal_has_a_code(name, arguments, error):
    result = run(Shop(), name, arguments)
    assert result.error is error and result.for_model.endswith(f"(error: {error})")


def test_a_rule_that_says_no_is_not_allowed():
    assert run(Shop(), "save_draft", DRAFT, ToolContext("m1", "electronics", Brief(segment="loyal"), None)).error is ToolError.NOT_ALLOWED


def test_a_read_is_tried_twice():
    shop = Shop(failures=1)
    assert run(shop, "find_products", {}).error is None and shop.calls == 2
    assert run(Shop(failures=2), "find_products", {}).error is ToolError.UNAVAILABLE


def test_a_write_is_tried_once():
    shop = Shop(failures=1)
    assert run(shop, "update_brief", {"segment": "loyal"}).error is ToolError.UNAVAILABLE and shop.calls == 1


def test_a_write_that_finishes_too_late_changes_nothing():
    release, context = threading.Event(), ToolContext("m1", "electronics", Brief(goal="old"), Draft(1, ["A"], 0, "loyal", 10, "عرض", "Offer"))
    assert run(Shop(wait=release), "update_brief", {"segment": "loyal", "goal": "new"}, context, seconds=0.1).error is ToolError.TIMEOUT
    release.set()
    assert context.brief == Brief(goal="old") and context.draft.version == 1
