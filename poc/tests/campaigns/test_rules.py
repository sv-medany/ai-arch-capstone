import pytest

from sanad.campaigns.domain.models import Brief, Draft, DraftStatus, Product
from sanad.campaigns.domain.rules import NotAllowed, approve_as_lead, approve_as_manager, choose_products, problems

HEADPHONES = Product("AUD-101", "Headphones", "electronics", 240, 299, 180)


def draft(discount=10, audience=100, **extra):
    return Draft(1, ["AUD-101"], discount, "loyal", audience, "ar", "en", **extra)


def test_the_managers_choices_beat_the_models():
    assert choose_products([HEADPHONES], Brief(must_include=["SKU-4471"], must_leave_out=["AUD-101"])) == ["SKU-4471"]


def test_low_margin_and_low_stock_are_caught():
    assert problems([HEADPHONES], Brief(), 10) == []
    assert "margin" in problems([HEADPHONES], Brief(), 40)[0]
    assert "stock" in problems([Product("X", "X", "electronics", 1, 100, 10)], Brief(), 0)[0]


def test_big_campaigns_need_two_people():
    assert approve_as_manager(draft(), 1) == DraftStatus.APPROVED
    assert approve_as_manager(draft(discount=30), 1) == approve_as_manager(draft(audience=20_000), 1) == DraftStatus.WAITING_FOR_LEAD


def test_only_the_reviewed_version_can_be_approved():
    with pytest.raises(NotAllowed):
        approve_as_manager(draft(), 2)


def test_the_lead_cannot_go_first():
    with pytest.raises(NotAllowed):
        approve_as_lead(draft(), 1)
