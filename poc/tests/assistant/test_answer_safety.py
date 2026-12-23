import pytest

from sanad.assistant.adapters.tools.demo_orders import DemoOrders
from sanad.assistant.domain.models import Chunk
from sanad.assistant.domain.output_guard import output_guard

SOURCE = [Chunk("returns-en-v2#3", "3. Electronics", "en", "2026-01-01", "9999-12-31")]


@pytest.mark.parametrize("bad", ["You have 7 days.", "7 days [returns-en-v9#1].", "Your refund is approved [returns-en-v2#3]."])
def test_unsafe_answers_are_caught(bad):
    assert output_guard(bad, SOURCE)


def test_a_cited_answer_passes():
    assert output_guard("You have 7 days [returns-en-v2#3].", SOURCE) == []


def test_another_customers_order_looks_like_a_missing_one():
    assert DemoOrders().get_order("2077", "c2") is not None
    assert DemoOrders().get_order("2077", "c1") is DemoOrders().get_order("9999", "c1") is None
