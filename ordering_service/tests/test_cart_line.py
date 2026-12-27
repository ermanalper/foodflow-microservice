import pytest

from domain.cart_line import CartLine
from domain.errors import InvalidQuantityError


@pytest.mark.parametrize("quantity", [1, 20])
def test_limits_are_allowed(quantity: int) -> None:  # BR-1
    assert CartLine("M1", quantity).quantity == quantity


@pytest.mark.parametrize("quantity", [-1, 0, 21])
def test_quantity_outside_limits_is_refused(quantity: int) -> None:  # BR-1
    with pytest.raises(InvalidQuantityError):
        CartLine("M1", quantity)

    line = CartLine("M1", 5)
    with pytest.raises(InvalidQuantityError):
        line.change_quantity(quantity)
    assert line.quantity == 5


def test_change_quantity() -> None:
    line = CartLine("M1", 5)
    line.change_quantity(2)
    assert line.quantity == 2


def test_increase_up_to_the_maximum() -> None:
    line = CartLine("M1", 15)
    line.increase(5)
    assert line.quantity == 20


@pytest.mark.parametrize("amount", [-1, 0, 6])
def test_refused_increase_changes_nothing(amount: int) -> None:
    line = CartLine("M1", 15)
    with pytest.raises(InvalidQuantityError):
        line.increase(amount)
    assert line.quantity == 15

