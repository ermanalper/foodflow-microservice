from datetime import datetime

from domain.clock import Clock
from domain.errors import RestaurantNotFoundError, InvalidCredentialsError
from domain.repositories.restaurant_repository import RestaurantRepository
from domain.restaurant import Restaurant
from domain.services.interfaces.restaurant_service import RestaurantService
from domain.menu_item import MenuItem
from domain.money import Money



# GRASP Controller (UC2-UC4, UC8); SOLID DIP: depends only on RestaurantRepository and Clock.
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

    def login_owner(self, restaurant_id: str, pin: str) -> str:
        restaurant = self._restaurants.get(restaurant_id)
        if restaurant is None or not restaurant.owner.matches_pin(pin):
            raise InvalidCredentialsError("Wrong restaurant id or PIN.")
        return restaurant.id


    def add_menu_item(self, restaurant_id: str, name: str, category: str, price: Money) -> MenuItem:
        restaurant = self.get_restaurant(restaurant_id)
        item = restaurant.create_menu_item(name, category, price)
        self._restaurants.save(restaurant)
        return item


    def update_menu_item(
        self, restaurant_id: str, item_id: str, price: Money | None, available: bool | None
    ) -> MenuItem:
        restaurant = self.get_restaurant(restaurant_id)
        item = restaurant.get_menu_item(item_id)
        if price is not None:
            item.change_price(price)
        if available is not None:
            item.set_available(available)
        self._restaurants.save(restaurant)
        return item