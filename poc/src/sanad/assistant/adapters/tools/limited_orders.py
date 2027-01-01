"""Wraps any Order Tool: two seconds at most, and a failed read is tried once more."""
from ....shared.time_limit import TimeLimit
from ...domain.models import Order
from ...domain.ports import OrderReader, OrdersUnavailable


class LimitedOrders(OrderReader):
    def __init__(self, orders: OrderReader, limit: TimeLimit | None = None):
        self.orders, self.limit = orders, limit or TimeLimit()

    def get_order(self, order_id: str, customer_id: str) -> Order | None:
        try:
            return self.limit.run(lambda: self.orders.get_order(order_id, customer_id), tries=2)
        except Exception as error:
            raise OrdersUnavailable(str(error)) from error
