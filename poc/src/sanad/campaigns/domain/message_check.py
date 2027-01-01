"""Checks the campaign's words before they are saved. A person still approves every draft after this."""
import re

from ...shared.dates import calendar_days
from ...shared.security.guards import mask
from ...shared.text import is_arabic, normalize
from .models import Brief, Product

LONGEST = 300                        # letters, so it fits a banner and a phone notification
PERCENT = re.compile(r"(\d+)\s*(?:%|٪|percent|(?:في ال|بال)م[ائي]+ه)")
HALF = re.compile(r"half[- ]price|half off|نصف السعر|نصف الثمن")
PRICE = re.compile(r"(?:sar|sr|ريال)\s*(\d+)|(\d+)(?:[.,]\d+)?\s*(?:sar|sr|ريال)")
LINK = re.compile(r"https?://|www\.")
# The Arabic is written the way normalize() leaves it.
CLAIMS = {
    "promises a guarantee": r"guarantee|risk[- ]free|مضمون|نضمن|ضمان",
    "promises something free": r"(?<![-\w])(?<!feel )free\b|no cost|مجان|هديه",
    "claims to be the best or cheapest": r"\b(the best|best (price|deal|quality)|cheapest|lowest price|number one|no\. ?1|unbeatable)\b(?![- ]sell)|الافضل(?! مبيع)|افضل سعر|ارخص|اقل سعر|رقم واحد",
    "makes a health claim": r"\b(cures?|heals?|treats|doctor[- ]recommended|clinically)\b|يعالج|يشفي|علاج|موصي به طبيا",
    "promises a refund": r"refund|money[- ]back|استرداد|استرجاع|نرجع لك",
}


def message_problems(brief: Brief, products: list[Product], message_ar: str, message_en: str) -> list[str]:
    """Returns a list of problems. An empty list means the words may be saved."""
    found = [] if is_arabic(message_ar) else ["the Arabic message is not in Arabic"]
    found += ["the English message is not in English"] if is_arabic(message_en) else []
    for language, text in (("Arabic", message_ar), ("English", message_en)):
        found += [f"the {language} message {problem}" for problem in _problems(text, brief, products)]
    return found


def _problems(text: str, brief: Brief, products: list[Product]) -> list[str]:
    plain = normalize(text)
    found = [name for name, pattern in CLAIMS.items() if re.search(pattern, plain)]
    offers = {int(n) for n in PERCENT.findall(plain)} | ({50} if HALF.search(plain) else set())
    if offers - {brief.discount}:
        found.append(f"states a discount other than {brief.discount}%")
    if wrong := {int(a or b) for a, b in PRICE.findall(plain)} - _real_prices(products, brief.discount):
        real = ", ".join(f"{p.sku} SAR {p.price:.0f}" for p in products)
        found.append(f"states the price {', '.join(map(str, sorted(wrong)))}, but the products in this draft cost: {real}")
    if calendar_days(text) - calendar_days(brief.goal):
        found.append("states a date the manager did not give")
    if LINK.search(plain):
        found.append("contains a link")
    if mask(text) != text:
        found.append("contains personal data")
    if len(text) > LONGEST:
        found.append(f"is longer than {LONGEST} letters")
    return found


def _real_prices(products: list[Product], discount: int) -> set[int]:
    prices = [price for p in products for price in (p.price, p.price * (1 - discount / 100))]
    return {whole for price in prices for whole in (int(price), round(price))}
