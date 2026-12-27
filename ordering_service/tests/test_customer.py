from decimal import Decimal

import pytest

from domain.address import Address
from domain.customer import Customer
from domain.district_map import DistrictMap
from domain.errors import (
    BelowMinimumBasketError,
    DomainError,
    InvalidEmailError,
    ItemUnavailableError,
    RestaurantClosedError,
)
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.order_line import OrderLine
from domain.order_status import OrderStatus
from domain.restaurant_info import RestaurantInfo


def test_new_customer_has_an_empty_cart() -> None:
    address = Address("Kadıköy", "Moda Cad. 1")
    customer = Customer("ayse@example.com", "Ayşe", "Yılmaz", address)

    assert customer.email == "ayse@example.com"
    assert customer.address == address
    assert customer.cart.is_empty()


def test_email_without_at_sign_is_refused() -> None:  # BR-8
    with pytest.raises(InvalidEmailError):
        Customer("ayse.example.com", "Ayşe", "Yılmaz", Address("Kadıköy", "Moda Cad. 1"))


def tl(amount: str) -> Money:
    return Money(Decimal(amount))


DISTRICTS = DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): 5.2}, same_district_km=2.0)


def make_restaurant(is_open: bool = True) -> RestaurantInfo:
    return RestaurantInfo("R01", "Kebapçı Mehmet", "Kadıköy", tl("150.00"), is_open)


def make_menu(price: str = "140.00", available: bool = True) -> dict[str, MenuItemInfo]:
    return {"R01-01": MenuItemInfo("R01-01", "Lahmacun", tl(price), available)}


def make_customer(quantity: int) -> Customer:
    customer = Customer("ayse@example.com", "Ayşe", "Yılmaz", Address("Kadıköy", "Moda Cad. 1"))
    customer.cart.add_item(make_restaurant(), make_menu()["R01-01"], quantity)
    return customer


def test_place_order_creates_the_order_from_the_cart() -> None:  # BR-6, BR-12
    order = make_customer(2).place_order(1001, make_restaurant(), make_menu(), DISTRICTS)

    assert order.order_number == 1001
    assert order.status is OrderStatus.PLACED
    assert order.customer_email == "ayse@example.com"
    assert order.delivery_address == Address("Kadıköy", "Moda Cad. 1")
    assert order.restaurant_id == "R01"
    assert order.lines == [OrderLine("R01-01", "Lahmacun", tl("140.00"), 2)]
    assert order.delivery_fee == tl("29.00")  # 15 + 2 x 7
    assert order.total() == tl("309.00")


def test_place_order_empties_the_cart_but_not_the_order() -> None:  # BR-7
    customer = make_customer(2)

    order = customer.place_order(1001, make_restaurant(), make_menu(), DISTRICTS)

    assert customer.cart.is_empty()
    assert customer.cart.restaurant_id is None
    assert len(order.lines) == 1


@pytest.mark.parametrize(
    ("quantity", "restaurant", "menu", "error"),
    [
        (1, make_restaurant(), make_menu(), BelowMinimumBasketError),  # F10, BR-11: 140 < 150
        (2, make_restaurant(is_open=False), make_menu(), RestaurantClosedError),  # BR-10
        (2, make_restaurant(), make_menu(available=False), ItemUnavailableError),  # BR-17
    ],
)
def test_refused_order_keeps_the_cart(
    quantity: int, restaurant: RestaurantInfo, menu: dict[str, MenuItemInfo], error: type[DomainError]
) -> None:
    customer = make_customer(quantity)

    with pytest.raises(error):
        customer.place_order(1001, restaurant, menu, DISTRICTS)
    assert [(line.item_id, line.quantity) for line in customer.cart.lines] == [("R01-01", quantity)]
