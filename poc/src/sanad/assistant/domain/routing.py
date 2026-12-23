"""Intent Router and Query Rewriter. Rules here; a small model can replace them later."""
import re

from ...shared.text import meanings
from .models import PinnedFacts

PRODUCTS = {"headphone": "headphones", "سماعات": "السماعات", "charger": "charger", "شاحن": "الشاحن", "food": "food", "اغذيه": "الأغذية"}
GREETING = re.compile(r"^\W*(hi|hello|hey|thanks|thank you|good (morning|evening)|السلام عليكم|مرحبا|اهلا|أهلا|شكرا)\W*$", re.I)
ORDER = re.compile(r"\border\b|طلبي|الطلب|طلب", re.I)
STATUS = re.compile(r"where|status|arriv(e|ing)\b|track|when will|وين|فين|متى|حالة", re.I)
POLICY = re.compile(r"return|refund|exchange|policy|open|seal|broken|damage|days|رجع|رجاع|استرداد|سياسة|فتح|مكسور|تالف", re.I)
POINTS_BACK = re.compile(r"\bit\b|\bthem\b|ه\W*$", re.I)
ORDER_NUMBER = re.compile(r"(?<![\w-])\d{4}(?!\w)")


def find_order_number(text: str) -> str | None:
    found = ORDER_NUMBER.search(text)
    return found.group() if found else None


def find_product(text: str) -> str | None:
    named = [PRODUCTS[w] for w in meanings(text) if w in PRODUCTS]
    return named[-1] if named else None


def route(text: str, pinned: PinnedFacts) -> set[str]:
    """Returns one or two of: small_talk, order, policy."""
    if GREETING.match(text):
        return {"small_talk"}
    roads = set()
    if ORDER.search(text) or text.strip().isdigit() or (STATUS.search(text) and pinned.order_id):
        roads.add("order")
    if POLICY.search(text) or not roads:
        roads.add("policy")
    if roads == {"policy"} and pinned.order_id and not find_product(text) and POINTS_BACK.search(text):
        roads.add("order")                 # "can I return it?" means the order we just discussed
    return roads


def rewrite(text: str, pinned: PinnedFacts) -> str:
    """Make a follow-up searchable by adding the product it refers to."""
    clean = re.sub(r"\[[A-Z_]+\]", " ", ORDER.sub(" ", ORDER_NUMBER.sub(" ", text)))
    clean = " ".join(clean.split())
    return clean if find_product(clean) or not pinned.product else f"{clean} ({pinned.product})"
