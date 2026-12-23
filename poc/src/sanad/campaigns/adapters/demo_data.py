"""Made-up catalogue, audience and staff. Production reads Commerce Core and the Customer Store."""
from ..domain.models import Product

PRODUCTS = [
    Product("AUD-101", "Wireless headphones", "electronics", 240, 299, 180), Product("AUD-102", "Studio headphones", "electronics", 60, 899, 610),
    Product("AUD-103", "Sport earbuds", "electronics", 12, 199, 110), Product("SKU-4471", "Fast charger", "electronics", 500, 89, 40),
    Product("COF-201", "Arabic coffee, 1 kg", "grocery", 320, 75, 48), Product("DAT-202", "Ajwa dates, 1 kg", "grocery", 180, 95, 60),
]
SEGMENTS = {"loyal": 4200, "new": 2600, "at risk": 1900, "all": 14500}      # only customers who agreed to messages
MANAGERS = {"m1": "electronics", "m2": "grocery"}


class DemoCatalogue:
    def search(self, category: str, words: str) -> list[Product]:
        wanted = [w.rstrip("s") for w in words.lower().split()]
        return [p for p in PRODUCTS if p.category == category and (not wanted or any(w in p.name.lower() for w in wanted))]

    def get(self, category: str, skus: list[str]) -> list[Product]:
        return [p for p in PRODUCTS if p.category == category and p.sku in skus]


class DemoAudience:
    def segments(self) -> list[str]:
        return list(SEGMENTS)

    def count(self, segment: str) -> int:
        return SEGMENTS[segment]


class DemoManagers:
    def category_of(self, manager_id: str) -> str | None:
        return MANAGERS.get(manager_id)
