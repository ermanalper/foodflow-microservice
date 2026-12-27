from decimal import Decimal

import pytest

from domain.errors import InvalidPriceError
from domain.menu_item import MenuItem
from domain.money import Money


def make_item() -> MenuItem:
    return MenuItem("R01-01", "Lahmacun", "Main", Money(Decimal("140.00")))


def test_new_item_is_available() -> None:
    assert make_item().available


def test_availability_can_be_changed() -> None:  # BR-17
    item = make_item()
    item.set_available(False)
    assert not item.available
    item.set_available(True)
    assert item.available


def test_price_can_be_changed() -> None:
    item = make_item()
    item.change_price(Money(Decimal("0.01")))
    assert item.price == Money(Decimal("0.01"))


@pytest.mark.parametrize("amount", ["0", "-1"])
def test_price_that_is_not_positive_is_refused(amount: str) -> None:  # BR-1
    price = Money(Decimal(amount))
    with pytest.raises(InvalidPriceError):
        MenuItem("R01-01", "Lahmacun", "Main", price)

    item = make_item()
    with pytest.raises(InvalidPriceError):
        item.change_price(price)
    assert item.price == Money(Decimal("140.00"))
