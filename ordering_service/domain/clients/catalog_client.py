from datetime import datetime
from typing import Protocol

from domain.menu_item_info import MenuItemInfo
from domain.restaurant_info import RestaurantInfo


# Unknown restaurant: RestaurantNotFoundError. No usable answer: ServiceUnavailableError.
class CatalogClient(Protocol):
    def get_restaurant(self, restaurant_id: str, at: datetime) -> RestaurantInfo: ...

    def get_menu(self, restaurant_id: str) -> dict[str, MenuItemInfo]: ...
