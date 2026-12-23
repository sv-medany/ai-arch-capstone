from ...shared.demo_data import CUSTOMERS, PRODUCTS
from ..domain.models import Item
from ..domain.ports import CustomerRepository, ItemRepository


class DemoItems(ItemRepository):
    def all(self) -> list[Item]:
        return [Item(sku, name, category, picture, price, stock > 0) for sku, name, category, stock, price, _cost, picture in PRODUCTS]


class DemoCustomers(CustomerRepository):
    def find(self, customer_id: str) -> tuple[str, str] | None:
        return CUSTOMERS.get(customer_id)
