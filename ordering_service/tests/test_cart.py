from decimal import Decimal

import pytest

from domain.cart import Cart
from domain.cart_line import CartLine
from domain.errors import (
    BelowMinimumBasketError,
    EmptyCartError,
    InvalidQuantityError,
    ItemNotInCartError,
    ItemUnavailableError,
    MenuItemNotFoundError,
    MultipleRestaurantsError,
    RestaurantClosedError,
)
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.order_line import OrderLine
from domain.restaurant_info import RestaurantInfo


def make_restaurant(id: str = "R1", is_open: bool = True) -> RestaurantInfo:
    return RestaurantInfo(id, "Kebapçı", "Kadıköy", Money(Decimal("150.00")), is_open)


def make_item(item_id: str = "M1", price: str = "50.00", available: bool = True) -> MenuItemInfo:
    return MenuItemInfo(item_id, f"Item {item_id}", Money(Decimal(price)), available)


def make_cart(quantity: int = 3) -> Cart:
    cart = Cart()
    cart.add_item(make_restaurant(), make_item(), quantity)
    return cart


def contents(cart: Cart) -> dict[str, int]:
    return {line.item_id: line.quantity for line in cart.lines}


def test_new_cart_is_empty() -> None:
    cart = Cart()
    assert cart.is_empty()
    assert cart.restaurant_id is None


def test_add_item() -> None:
    cart = make_cart(2)
    assert not cart.is_empty()
    assert cart.restaurant_id == "R1"
    assert contents(cart) == {"M1": 2}


def test_adding_the_same_item_increases_its_line() -> None:  # BR-3
    cart = make_cart(2)
    cart.add_item(make_restaurant(), make_item(), 3)
    assert len(cart.lines) == 1
    assert contents(cart) == {"M1": 5}


def test_item_of_another_restaurant_is_refused() -> None:  # BR-2
    cart = make_cart(2)
    with pytest.raises(MultipleRestaurantsError):
        cart.add_item(make_restaurant("R2"), make_item("M9"), 1)
    assert cart.restaurant_id == "R1"
    assert contents(cart) == {"M1": 2}


def test_closed_restaurant_is_refused() -> None:  # BR-10
    cart = Cart()
    with pytest.raises(RestaurantClosedError):
        cart.add_item(make_restaurant(is_open=False), make_item(), 1)
    assert cart.is_empty()


def test_unavailable_item_is_refused() -> None:  # BR-17
    cart = Cart()
    with pytest.raises(ItemUnavailableError):
        cart.add_item(make_restaurant(), make_item(available=False), 1)
    assert cart.is_empty()


def test_invalid_quantity_leaves_the_cart_empty() -> None:  # BR-1
    cart = Cart()
    with pytest.raises(InvalidQuantityError):
        cart.add_item(make_restaurant(), make_item(), 21)
    assert cart.is_empty()
    assert cart.restaurant_id is None


def test_change_quantity() -> None:
    cart = make_cart(2)
    cart.change_quantity("M1", 7)
    assert contents(cart) == {"M1": 7}


def test_item_that_is_not_in_the_cart_is_refused() -> None:
    cart = make_cart()
    with pytest.raises(ItemNotInCartError):
        cart.change_quantity("M9", 1)
    with pytest.raises(ItemNotInCartError):
        cart.remove_item("M9")


def test_restaurant_is_forgotten_only_after_the_last_item() -> None:
    cart = make_cart()
    cart.add_item(make_restaurant(), make_item("M2"), 1)
    cart.remove_item("M1")
    assert cart.restaurant_id == "R1"
    cart.remove_item("M2")
    assert cart.is_empty()
    assert cart.restaurant_id is None


def test_clear() -> None:
    cart = make_cart()
    cart.clear()
    assert cart.is_empty()
    assert cart.restaurant_id is None


def test_price_lines_uses_the_live_menu() -> None:  # BR-17
    cart = make_cart(3)
    new_price = make_item(price="60.00")
    assert cart.price_lines({"M1": new_price}) == [OrderLine("M1", "Item M1", Money(Decimal("60.00")), 3)]


def test_price_lines_refuses_an_item_that_is_not_on_the_menu() -> None:
    with pytest.raises(MenuItemNotFoundError):
        make_cart().price_lines({})


def test_can_order_exactly_at_the_minimum_basket() -> None:  # BR-11: 3 x 50 = 150
    make_cart(3).check_can_order(make_restaurant(), {"M1": make_item()})


def test_cannot_order_below_the_minimum_basket() -> None:  # BR-11
    with pytest.raises(BelowMinimumBasketError):
        make_cart(3).check_can_order(make_restaurant(), {"M1": make_item(price="49.99")})


def test_cannot_order_an_empty_cart() -> None:  # BR-4
    with pytest.raises(EmptyCartError):
        Cart().check_can_order(make_restaurant(), {})


def test_cannot_order_from_a_closed_restaurant() -> None:  # BR-10
    with pytest.raises(RestaurantClosedError):
        make_cart().check_can_order(make_restaurant(is_open=False), {"M1": make_item()})


def test_cannot_order_an_item_that_became_unavailable() -> None:  # BR-17
    with pytest.raises(ItemUnavailableError):
        make_cart().check_can_order(make_restaurant(), {"M1": make_item(available=False)})


@pytest.mark.parametrize(
    ("restaurant_id", "item_ids"),
    [(None, ["M1"]), ("R1", []), ("R1", ["M1", "M1"])],
)
def test_inconsistent_saved_cart_is_refused(restaurant_id: str | None, item_ids: list[str]) -> None:
    with pytest.raises(ValueError):
        Cart(restaurant_id, [CartLine(item_id, 1) for item_id in item_ids])
