from abc import abstractmethod
from datetime import datetime
from typing import Protocol

from domain.restaurant import Restaurant


class RestaurantService(Protocol):
    @abstractmethod
    def find_restaurants(self, cuisine: str | None, district: str | None) -> list[Restaurant]: ...

    @abstractmethod
    def get_restaurant(self, restaurant_id: str) -> Restaurant: ...

    @abstractmethod
    def is_open(self, restaurant_id: str, at: datetime | None) -> bool: ...
