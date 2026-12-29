import json
from datetime import time
from decimal import Decimal
from pathlib import Path
from threading import Lock
from typing import Any

from domain.errors import DomainError, PersistenceError
from domain.menu_item import MenuItem
from domain.money import Money
from domain.opening_interval import OpeningInterval
from domain.repositories.restaurant_repository import RestaurantRepository
from domain.restaurant import Restaurant
from domain.restaurant_owner_role import RestaurantOwnerRole

# The position of a day is its date.weekday()
DAYS = ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY")


# GRASP Pure Fabrication & SOLID DIP: implements RestaurantRepository with hand-written JSON mapping.
# Reads the state file on every call, so a restaurant that was changed but not saved is simply lost.
class JsonRestaurantRepository(RestaurantRepository):
    def __init__(self, seed_path: Path, state_path: Path) -> None:
        self._seed_path = seed_path
        self._state_path = state_path
        self._lock = Lock()  # FastAPI runs requests in separate threads
        if not state_path.exists():  # first start: the seed file itself never changes
            self._write(self._read(seed_path))
        self._read(state_path)  # BR-18: a damaged file stops the service at start

    def get_all(self) -> list[Restaurant]:
        with self._lock:
            return list(self._read(self._state_path).values())

    def get(self, restaurant_id: str) -> Restaurant | None:
        with self._lock:
            return self._read(self._state_path).get(restaurant_id)

    def save(self, restaurant: Restaurant) -> None:
        with self._lock:
            restaurants = self._read(self._state_path)
            restaurants[restaurant.id] = restaurant
            self._write(restaurants)

    def _read(self, path: Path) -> dict[str, Restaurant]:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise PersistenceError(f"Cannot read {path}: {error}") from error
        try:
            data = json.loads(text, parse_float=Decimal)
            restaurants = [self._to_restaurant(row) for row in data["restaurants"]]
            return self._by_id(restaurants)
        # ArithmeticError: Decimal refuses text that is not a number
        except (KeyError, TypeError, ValueError, AttributeError, ArithmeticError, DomainError) as error:
            raise PersistenceError(f"The restaurant file {path} is damaged: {error!r}") from error

    def _write(self, restaurants: dict[str, Restaurant]) -> None:
        content = {"restaurants": [self._to_dict(restaurant) for restaurant in restaurants.values()]}
        # a temporary file is written first, so a failed write never leaves a half-written file
        temp = self._state_path.with_name(self._state_path.name + ".tmp")
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
            temp.replace(self._state_path)
        except OSError as error:
            raise PersistenceError(f"Cannot write {self._state_path}: {error}") from error

    # Amounts are written as text, because a JSON number would pass through float
    def _to_dict(self, restaurant: Restaurant) -> dict[str, Any]:
        return {
            "id": restaurant.id,
            "name": restaurant.name,
            "cuisine": restaurant.cuisine,
            "district": restaurant.district,
            "minimumBasket": str(restaurant.min_basket.amount),
            "ownerPin": restaurant.owner.pin,
            "openingHours": {
                DAYS[day]: f"{interval.start:%H:%M}-{interval.end:%H:%M}"
                for day, interval in restaurant.opening_hours.items()
            },
            "menu": [
                {
                    "id": item.id,
                    "name": item.name,
                    "category": item.category,
                    "price": str(item.price.amount),
                    "available": item.available,
                }
                for item in restaurant.menu.values()
            ],
        }

    def _to_restaurant(self, data: dict[str, Any]) -> Restaurant:
        items = [
            MenuItem(row["id"], row["name"], row["category"], Money(Decimal(row["price"])), row["available"])
            for row in data["menu"]
        ]
        return Restaurant(
            id=data["id"],
            name=data["name"],
            cuisine=data["cuisine"],
            district=data["district"],
            min_basket=Money(Decimal(data["minimumBasket"])),
            owner=RestaurantOwnerRole(data["ownerPin"]),
            opening_hours={DAYS.index(day): self._to_interval(hours) for day, hours in data["openingHours"].items()},
            menu=self._by_id(items),
        )

    def _to_interval(self, hours: str) -> OpeningInterval:
        start, end = hours.split("-")
        return OpeningInterval(time.fromisoformat(start), time.fromisoformat(end))

    # A repeated id would silently drop data
    def _by_id[T: (Restaurant, MenuItem)](self, entities: list[T]) -> dict[str, T]:
        by_id = {entity.id: entity for entity in entities}
        if len(by_id) != len(entities):
            raise ValueError("an id appears twice")
        return by_id
