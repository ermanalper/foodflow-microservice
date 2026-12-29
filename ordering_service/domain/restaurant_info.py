from dataclasses import dataclass

from domain.money import Money


# GRASP Low Coupling: Ordering's read-only snapshot of a Catalog restaurant.
@dataclass(frozen=True)
class RestaurantInfo:
    id: str
    name: str
    district: str
    min_basket: Money
    is_open: bool