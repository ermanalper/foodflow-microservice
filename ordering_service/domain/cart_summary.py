from dataclasses import dataclass
from decimal import Decimal

from domain.money import Money
from domain.order_line import OrderLine
from domain.restaurant_info import RestaurantInfo


@dataclass(frozen=True)
class CartSummary:
    restaurant: RestaurantInfo | None
    lines: list[OrderLine]
    delivery_fee: Money

    def subtotal(self) -> Money:
        return sum((line.line_total() for line in self.lines), Money(Decimal(0)))

    def total(self) -> Money:
        return self.subtotal() + self.delivery_fee
