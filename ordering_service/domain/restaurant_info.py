from dataclasses import dataclass

from domain.money import Money


@dataclass(frozen=True)
class RestaurantInfo:
    id: str
    name: str
    district: str
    min_basket: Money
    is_open: bool