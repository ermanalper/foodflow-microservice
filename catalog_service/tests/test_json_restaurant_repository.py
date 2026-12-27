import json
from datetime import time
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from domain.errors import PersistenceError
from domain.money import Money
from domain.opening_interval import OpeningInterval
from infrastructure.dal.json_restaurant_repository import JsonRestaurantRepository

REAL_SEED = Path(__file__).parent.parent / "data" / "restaurants.json"
ITEM = {"id": "R01-01", "name": "Künefe", "category": "Dessert", "price": 180.1, "available": False}
RESTAURANT = {
    "id": "R01",
    "name": "Kebapçı Mehmet",
    "cuisine": "Turkish",
    "district": "Kadıköy",
    "deliveryFee": 25.0,
    "minimumBasket": 150,
    "ownerPin": "0111",
    "openingHours": {"MONDAY": "10:00-23:00", "SUNDAY": "12:00-00:30"},
    "menu": [ITEM],
}


@pytest.fixture
def seed(tmp_path: Path) -> Path:
    path = tmp_path / "restaurants.json"
    write(path, RESTAURANT)
    return path


@pytest.fixture
def state(tmp_path: Path) -> Path:
    return tmp_path / "state" / "restaurants.json"


def write(path: Path, *restaurants: dict[str, Any]) -> None:
    path.write_text(json.dumps({"restaurants": restaurants}), encoding="utf-8")


def test_first_start_reads_the_seed(seed: Path, state: Path) -> None:
    restaurant = JsonRestaurantRepository(seed, state).get("R01")

    assert restaurant is not None
    assert (restaurant.name, restaurant.cuisine, restaurant.district) == ("Kebapçı Mehmet", "Turkish", "Kadıköy")
    assert restaurant.min_basket == Money(Decimal("150"))
    assert restaurant.owner.matches_pin("0111")
    assert restaurant.opening_hours == {
        0: OpeningInterval(time(10), time(23)),
        6: OpeningInterval(time(12), time(0, 30)),
    }
    item = restaurant.get_menu_item("R01-01")
    assert (item.name, item.category, item.price) == ("Künefe", "Dessert", Money(Decimal("180.1")))
    assert not item.available


def test_menu_changes_survive_a_restart_and_leave_the_seed_unchanged(seed: Path, state: Path) -> None:  # BR-18
    seed_before = seed.read_bytes()
    repository = JsonRestaurantRepository(seed, state)
    restaurant = repository.get("R01")
    assert restaurant is not None
    restaurant.get_menu_item("R01-01").change_price(Money(Decimal("199.99")))
    restaurant.get_menu_item("R01-01").set_available(True)
    restaurant.create_menu_item("Ayran", "Drink", Money(Decimal("40.00")))
    repository.save(restaurant)

    restored = JsonRestaurantRepository(seed, state).get("R01")

    assert restored is not None
    assert restored.get_menu_item("R01-01").price == Money(Decimal("199.99"))
    assert restored.get_menu_item("R01-01").available
    assert restored.get_menu_item("R01-02").name == "Ayran"
    assert restored.opening_hours == restaurant.opening_hours
    assert restored.min_basket == restaurant.min_basket
    assert restored.owner.pin == "0111"
    assert seed.read_bytes() == seed_before


def test_change_without_save_is_lost(seed: Path, state: Path) -> None:
    repository = JsonRestaurantRepository(seed, state)
    restaurant = repository.get("R01")
    assert restaurant is not None
    restaurant.create_menu_item("Ayran", "Drink", Money(Decimal("40.00")))

    unchanged = repository.get("R01")

    assert unchanged is not None
    assert list(unchanged.menu) == ["R01-01"]


def test_save_keeps_the_other_restaurants_and_their_order(seed: Path, state: Path) -> None:
    write(seed, RESTAURANT, RESTAURANT | {"id": "R02"})
    repository = JsonRestaurantRepository(seed, state)
    first = repository.get("R01")
    assert first is not None

    repository.save(first)

    assert [restaurant.id for restaurant in repository.get_all()] == ["R01", "R02"]


def test_unknown_restaurant_is_none(seed: Path, state: Path) -> None:
    assert JsonRestaurantRepository(seed, state).get("R99") is None


def test_missing_seed_is_reported(tmp_path: Path, state: Path) -> None:
    with pytest.raises(PersistenceError):
        JsonRestaurantRepository(tmp_path / "missing.json", state)


@pytest.mark.parametrize("text", ["", "{", "[]", "{}", '{"restaurants": [1]}'])
def test_damaged_state_stops_the_start_and_is_kept(seed: Path, state: Path, text: str) -> None:  # BR-18
    state.parent.mkdir()
    state.write_text(text, encoding="utf-8")

    with pytest.raises(PersistenceError):
        JsonRestaurantRepository(seed, state)
    assert state.read_text(encoding="utf-8") == text


@pytest.mark.parametrize(
    "change",
    [
        {"openingHours": {"FUNDAY": "10:00-23:00"}},
        {"openingHours": {"MONDAY": "10:00"}},
        {"openingHours": {"MONDAY": None}},
        {"minimumBasket": "a lot"},
        {"menu": [ITEM | {"price": 0}]},
        {"menu": [ITEM, ITEM]},
    ],
)
def test_damaged_seed_is_reported_and_not_copied(seed: Path, state: Path, change: dict[str, Any]) -> None:
    write(seed, RESTAURANT | change)

    with pytest.raises(PersistenceError):
        JsonRestaurantRepository(seed, state)
    assert not state.exists()


def test_repeated_restaurant_id_is_reported(seed: Path, state: Path) -> None:
    write(seed, RESTAURANT, RESTAURANT)
    with pytest.raises(PersistenceError):
        JsonRestaurantRepository(seed, state)


def test_shipped_seed_file_is_valid(state: Path) -> None:
    restaurants = JsonRestaurantRepository(REAL_SEED, state).get_all()
    assert [restaurant.id for restaurant in restaurants] == ["R01", "R02", "R03", "R04", "R05", "R06"]
