"""Order Tool: read-only, with ownership checked in code. All data is made up."""
from ...domain.models import Order

ORDERS = {
    "1042": ("c1", Order("1042", "headphones", "delivered", "2026-12-15")),
    "1043": ("c1", Order("1043", "charger SKU-4471", "on the way", "2026-12-21")),
    "2077": ("c2", Order("2077", "coffee", "delivered", "2026-12-18")),
}


class DemoOrders:
    def get_order(self, order_id: str, customer_id: str) -> Order | None:
        owner, order = ORDERS.get(order_id, (None, None))
        return order if owner == customer_id else None      # "not yours" and "doesn't exist" look the same
