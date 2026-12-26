from dataclasses import dataclass

from domain.money import Money


# BR-7: the name and price are copies, so later menu changes do not touch them
@dataclass(frozen=True)
class OrderLine:
    item_id: str
    name: str
    price: Money
    quantity: int

    def line_total(self) -> Money:
        return self.price * self.quantity
