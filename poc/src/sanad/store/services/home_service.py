from ..domain.models import Home
from ..domain.ports import CustomerRepository, ItemRepository, OfferReader
from ..domain.pricing import offers_for, price


class HomeService:
    def __init__(self, items: ItemRepository, customers: CustomerRepository, offers: OfferReader):
        self.items, self.customers, self.offers = items, customers, offers

    def home(self, customer_id: str) -> Home:
        name, segment = self.customers.find(customer_id) or ("Guest", None)
        offers = offers_for(segment, self.offers.live())
        return Home(name, offers, [price(item, offers) for item in self.items.all()])
