from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest

from dependencies import DATA_DIR
from domain.clock import Clock
from domain.errors import (
    InvalidCredentialsError,
    InvalidPriceError,
    MenuItemNotFoundError,
    RestaurantNotFoundError,
)
from domain.money import Money
from domain.services.impl.restaurant_service_impl import RestaurantServiceImpl
from infrastructure.dal.json_restaurant_repository import JsonRestaurantRepository

class FixedClock(Clock):
    def now(self) -> datetime:
        return datetime(2026, 11, 23, 10, 30)


@pytest.fixture
def service(tmp_path: Path) -> RestaurantServiceImpl:
    repository = JsonRestaurantRepository(DATA_DIR / "restaurants.json", tmp_path / "restaurants.json")
    return RestaurantServiceImpl(repository, FixedClock())


def test_is_open_uses_the_given_time_or_the_clock(service: RestaurantServiceImpl) -> None:  # BR-10
    assert service.is_open("R01", None)
    assert not service.is_open("R01", datetime(2026, 11, 23, 9, 0))


def test_is_open_refuses_an_unknown_restaurant(service: RestaurantServiceImpl) -> None:
    with pytest.raises(RestaurantNotFoundError):
        service.is_open("R99", None)


def test_login_owner_accepts_valid_pin(service: RestaurantServiceImpl) -> None:  # CO7
    assert service.login_owner("R01", "1111") == "R01"



@pytest.mark.parametrize(("restaurant_id", "pin"), [("R01", "9999"), ("R99", "1111")])
def test_login_owner_refuses_wrong_pin_or_unknown_restaurant(
    service: RestaurantServiceImpl, restaurant_id: str, pin: str
) -> None:  # CO7
    with pytest.raises(InvalidCredentialsError):
        service.login_owner(restaurant_id, pin)


def test_add_menu_item_creates_and_persists_item(service: RestaurantServiceImpl) -> None:  # CO8, BR-18
    item = service.add_menu_item("R01", "Baklava", "Dessert", Money(Decimal("210.00")))

    assert (item.id, item.name, item.category, item.price, item.available) == (
        "R01-08",
        "Baklava",
        "Dessert",
        Money(Decimal("210.00")),
        True,
    )
    saved = service.get_restaurant("R01").get_menu_item("R01-08")
    assert saved.name == "Baklava"
    assert saved.price == Money(Decimal("210.00"))



def test_add_menu_item_refuses_non_positive_price_without_saving(service: RestaurantServiceImpl) -> None:  # BR-1
    with pytest.raises(InvalidPriceError):
        service.add_menu_item("R01", "Free", "Main", Money(Decimal("0")))

    assert "R01-08" not in service.get_restaurant("R01").menu



def test_add_menu_item_refuses_unknown_restaurant(service: RestaurantServiceImpl) -> None:
    with pytest.raises(RestaurantNotFoundError):
        service.add_menu_item("R99", "Baklava", "Dessert", Money(Decimal("210.00")))



def test_update_menu_item_changes_price_and_availability_independently(
    service: RestaurantServiceImpl,
) -> None:  # CO9, CO10, BR-17, BR-18
    service.update_menu_item("R01", "R01-01", Money(Decimal("165.00")), None)
    after_price = service.get_restaurant("R01").get_menu_item("R01-01")
    assert after_price.price == Money(Decimal("165.00"))
    assert after_price.available is True

    service.update_menu_item("R01", "R01-01", None, False)
    after_availability = service.get_restaurant("R01").get_menu_item("R01-01")
    assert after_availability.price == Money(Decimal("165.00"))
    assert after_availability.available is False



def test_update_menu_item_invalid_price_does_not_change_availability(
    service: RestaurantServiceImpl,
) -> None:  # BR-1 (atomicity)
    with pytest.raises(InvalidPriceError):
        service.update_menu_item("R01", "R01-01", Money(Decimal("-5")), False)

    unchanged = service.get_restaurant("R01").get_menu_item("R01-01")
    assert unchanged.price == Money(Decimal("140.0"))
    assert unchanged.available is True



def test_update_menu_item_refuses_unknown_restaurant_or_item(service: RestaurantServiceImpl) -> None:
    with pytest.raises(RestaurantNotFoundError):
        service.update_menu_item("R99", "R01-01", Money(Decimal("150.00")), None)

    with pytest.raises(MenuItemNotFoundError):
        service.update_menu_item("R01", "R01-99", Money(Decimal("150.00")), None)