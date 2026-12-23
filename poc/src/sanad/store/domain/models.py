from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    sku: str
    name: str
    category: str
    picture: str
    price: float
    in_stock: bool


@dataclass(frozen=True)
class Offer:
    segment: str
    discount: int
    message_ar: str
    message_en: str
    products: list[str]


@dataclass(frozen=True)
class PricedItem:
    item: Item
    price: float
    discount: int


@dataclass(frozen=True)
class Home:
    """What one customer sees."""
    greeting: str
    offers: list[Offer]
    items: list[PricedItem]


@dataclass(frozen=True)
class ServiceState:
    name: str
    is_up: bool
    detail: dict | None = None
