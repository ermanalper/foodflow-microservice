from abc import abstractmethod
from datetime import datetime
from typing import Protocol

from domain.restaurant import Restaurant
from domain.menu_item import MenuItem
from domain.money import Money


class RestaurantService(Protocol):
    @abstractmethod
    def find_restaurants(self, cuisine: str | None, district: str | None) -> list[Restaurant]: ...

    @abstractmethod
    def get_restaurant(self, restaurant_id: str) -> Restaurant: ...

    @abstractmethod
    def is_open(self, restaurant_id: str, at: datetime | None) -> bool: ...

    @abstractmethod
    def login_owner(self, restaurant_id: str, pin: str) -> str: ...

    @abstractmethod
    def add_menu_item(self, restaurant_id: str, name: str, category: str, price: Money) -> MenuItem: ...

    @abstractmethod
    def update_menu_item(
        self, restaurant_id: str, item_id: str, price: Money | None, available: bool | None
    ) -> MenuItem: ...