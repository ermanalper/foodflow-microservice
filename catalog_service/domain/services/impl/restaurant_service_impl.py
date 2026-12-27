from datetime import datetime

from domain.clock import Clock
from domain.errors import RestaurantNotFoundError
from domain.repositories.restaurant_repository import RestaurantRepository
from domain.restaurant import Restaurant
from domain.services.interfaces.restaurant_service import RestaurantService


class RestaurantServiceImpl(RestaurantService):
    def __init__(self, restaurants: RestaurantRepository, clock: Clock) -> None:
        self._restaurants = restaurants
        self._clock = clock

    #empty district or cuisine matches all
    def find_restaurants(self, cuisine: str | None, district: str | None) -> list[Restaurant]:
        restaurants = self._restaurants.get_all()
        return [r for r in restaurants if r.matches(cuisine, district)]

    def get_restaurant(self, restaurant_id: str) -> Restaurant:
        restaurant = self._restaurants.get(restaurant_id)
        if restaurant is None:
            raise RestaurantNotFoundError(f"There is no restaurant {restaurant_id}.")
        return restaurant

    # no time given means now
    def is_open(self, restaurant_id: str, at: datetime | None) -> bool:
        return self.get_restaurant(restaurant_id).is_open_at(self._clock.now() if at is None else at)
