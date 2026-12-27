from typing import Protocol

from domain.restaurant import Restaurant


class RestaurantRepository(Protocol):
    def get_all(self) -> list[Restaurant]: ...

    def get(self, restaurant_id: str) -> Restaurant | None: ...

    def save(self, restaurant: Restaurant) -> None: ...
