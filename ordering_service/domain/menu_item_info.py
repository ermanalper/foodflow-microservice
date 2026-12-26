from dataclasses import dataclass

from domain.money import Money


@dataclass(frozen=True)
class MenuItemInfo:
    item_id: str
    name: str
    price: Money
    available: bool
