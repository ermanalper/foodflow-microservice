from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from domain.menu_item_info import MenuItemInfo
from domain.money import Money


def make_item(price: str = "140.00") -> MenuItemInfo:
    return MenuItemInfo(item_id="M1", name="Adana Kebap", price=Money(Decimal(price)), available=True)


def test_keeps_the_given_values() -> None:
    item = make_item()

    assert item.item_id == "M1"
    assert item.name == "Adana Kebap"
    assert item.price == Money(Decimal("140.00"))
    assert item.available is True


def test_items_with_same_values_are_equal() -> None:
    assert make_item() == make_item()


def test_items_with_different_prices_are_not_equal() -> None:
    assert make_item("140.00") != make_item("150.00")


def test_cannot_be_changed() -> None:
    item = make_item()

    with pytest.raises(FrozenInstanceError):
        setattr(item, "available", False)
