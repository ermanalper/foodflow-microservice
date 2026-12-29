from dataclasses import dataclass

from domain.money import Money


# GRASP Low Coupling: Ordering's read-only snapshot of a Catalog menu item.
@dataclass(frozen=True)
class MenuItemInfo:
    item_id: str
    name: str
    price: Money
    available: bool
