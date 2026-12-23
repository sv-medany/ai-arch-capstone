"""What the API returns."""
from pydantic import BaseModel, ConfigDict


class FromDomain(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ItemView(FromDomain):
    sku: str
    name: str
    category: str
    picture: str
    price: float


class PricedItemView(FromDomain):
    item: ItemView
    price: float
    discount: int


class OfferView(FromDomain):
    discount: int
    message_ar: str
    message_en: str


class HomeView(FromDomain):
    greeting: str
    offers: list[OfferView]
    items: list[PricedItemView]


class ServiceStateView(FromDomain):
    name: str
    is_up: bool
    detail: dict | None


class PageSettings(BaseModel):
    assistant_page: str
    portal_page: str
