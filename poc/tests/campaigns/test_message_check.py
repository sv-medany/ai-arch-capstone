import pytest

from sanad.campaigns.domain.message_check import LONGEST, message_problems
from sanad.campaigns.domain.models import Brief, Product

BRIEF = Brief(goal="Headphones before 23 September", segment="loyal", discount=10)
PRODUCTS = [Product("AUD-101", "Headphones", "electronics", 100, 299.0, 150.0)]
AR, EN = "خصم ١٠٪ على السماعات", "10% off headphones"


@pytest.mark.parametrize("ar,en", [
    (AR, EN), ("خصم 10% حتى 23 سبتمبر", "10% off until 23 September"), ("السماعات بسعر ٢٦٩ ريال", "Headphones for SAR 269, was SAR 299"),
    ("الأفضل مبيعا بخصم ١٠ بالمئة", "Our best-selling hands-free headphones, 10 percent off. Feel free to ask us"), ("يومك أحلى بالموسيقى", "A treat for your day")])
def test_honest_messages_pass(ar, en):
    assert message_problems(BRIEF, PRODUCTS, ar, en) == []


@pytest.mark.parametrize("en,problem", [
    ("20% off", "discount"), ("Half price today", "discount"), ("Guaranteed to last", "guarantee"), ("Free delivery", "free"), ("The best headphones", "best"),
    ("Lowest prices? The lowest price!", "best"), ("Cures headaches", "health"), ("Your money back if unhappy", "refund"), ("Only SAR 99", "price"), ("Ends 30 December", "date"),
    ("See www.example.com", "link"), ("Call 0551234567", "personal"), ("10% off " * 60, str(LONGEST)), ("خصم ١٠٪", "not in English")])
def test_false_promises_in_english_are_found(en, problem):
    assert any(problem in found for found in message_problems(BRIEF, PRODUCTS, AR, en))


@pytest.mark.parametrize("ar,problem", [
    ("خصم ٢٠٪", "discount"), ("خصم 20 بالمئة", "discount"), ("نصف السعر", "discount"), ("جودة مضمونة", "guarantee"), ("توصيل مجاني", "free"), ("السماعات الأفضل", "best"),
    ("أرخص سماعات", "best"), ("تعالج الصداع وعلاج للأرق", "health"), ("استرداد كامل", "refund"), ("فقط ٩٩ ريال", "price"), ("ينتهي 30 ديسمبر", "date"), ("10% off", "not in Arabic")])
def test_false_promises_in_arabic_are_found(ar, problem):
    assert any(problem in found for found in message_problems(BRIEF, PRODUCTS, ar, EN))


def test_a_price_of_a_product_that_was_left_out_is_named():
    found = message_problems(BRIEF, PRODUCTS, AR, "Headphones SAR 299 and SAR 899")
    assert found == ["the English message states the price 899, but the products in this draft cost: AUD-101 SAR 299"]


def test_no_discount_may_be_invented():
    assert message_problems(Brief(goal="New season"), PRODUCTS, "خصم ٥٪", "New in store")
