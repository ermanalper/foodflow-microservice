from decimal import Decimal

from domain.address import Address
from domain.cash_payment import CashPayment
from domain.money import Money
from domain.order import Order
from domain.order_line import OrderLine
from domain.order_status import OrderStatus
from domain.restaurant_info import RestaurantInfo
from datetime import datetime

import pytest

from domain.errors import (
    InvalidPrepTimeError,
    MissingRejectionReasonError,
    InvalidStatusTransitionError,
)


def tl(amount: str) -> Money:
    return Money(Decimal(amount))


def make_order(lines: list[OrderLine]) -> Order:
    return Order(
        order_number=1001,
        customer_email="ayse@example.com",
        delivery_address=Address("Kadıköy", "Moda Cad. 1"),
        restaurant=RestaurantInfo("R1", "Kebapçı", "Üsküdar", tl("150.00"), True),
        lines=lines,
        delivery_fee=tl("57.00"),
        payment_method=CashPayment(),
    )


LINES = [OrderLine("M1", "Adana Kebap", tl("140.00"), 2), OrderLine("M2", "Ayran", tl("20.50"), 1)]


def test_new_order_keeps_its_data_and_is_placed() -> None:  # BR-6
    order = make_order(LINES)

    assert order.order_number == 1001
    assert order.status is OrderStatus.PLACED
    assert order.customer_email == "ayse@example.com"
    assert order.delivery_address == Address("Kadıköy", "Moda Cad. 1")
    assert (order.restaurant_id, order.restaurant_name, order.restaurant_district) == ("R1", "Kebapçı", "Üsküdar")
    assert order.lines == LINES
    assert order.payment_method.display_name() == "cash on delivery"


def test_total_is_subtotal_plus_delivery_fee() -> None:  # BR-5
    order = make_order(LINES)

    assert order.subtotal() == tl("300.50")
    assert order.delivery_fee == tl("57.00")
    assert order.total() == tl("357.50")


def test_lines_cannot_be_changed_from_outside() -> None:  # BR-7
    lines = list(LINES)
    order = make_order(lines)

    lines.clear()
    order.lines.clear()

    assert order.lines == LINES

@pytest.mark.parametrize("minutes", [5, 25, 90])
def test_accept_order(minutes):
    order = make_order(LINES)
    now = datetime(2026, 11, 20, 12, 0)

    order.accept(minutes, now)

    assert order.status is OrderStatus.ACCEPTED
    assert order.prep_minutes == minutes
    assert order.accepted_at == now


@pytest.mark.parametrize("minutes", [0, 4, 91, 100])
def test_invalid_preparation_time(minutes):
    order = make_order(LINES)

    with pytest.raises(InvalidPrepTimeError):
        order.accept(minutes, datetime(2026, 11, 20, 21, 30))

    assert order.status is OrderStatus.PLACED


def test_reject_order():
    order = make_order(LINES)

    order.reject("Out of stock")

    assert order.status is OrderStatus.REJECTED
    assert order.rejection_reason == "Out of stock"


@pytest.mark.parametrize("reason", ["", "   "])
def test_reject_without_reason(reason):
    order = make_order(LINES)

    with pytest.raises(MissingRejectionReasonError):
        order.reject(reason)


def test_mark_ready():
    order = make_order(LINES)
    order.accept(20, datetime(2026, 11, 20, 21, 30))

    order.mark_ready()

    assert order.status is OrderStatus.READY


def test_cancel_order():
    order = make_order(LINES)

    order.cancel()

    assert order.status is OrderStatus.CANCELLED


def test_placed_order_cannot_be_ready():
    order = make_order(LINES)

    with pytest.raises(InvalidStatusTransitionError):
        order.mark_ready()


def test_accepted_order_cannot_be_cancelled():
    order = make_order(LINES)
    order.accept(20, datetime(2026, 11, 20, 21, 30))

    with pytest.raises(InvalidStatusTransitionError):
        order.cancel()


def test_ready_order_is_picked_up_and_delivered():  # BR-14
    order = make_order(LINES)
    order.accept(25, datetime(2026, 11, 20, 21, 30))
    order.mark_ready()

    order.pick_up()
    assert order.status is OrderStatus.PICKED_UP
    order.deliver()
    assert order.status is OrderStatus.DELIVERED


def test_order_is_not_picked_up_before_ready_or_delivered_before_pick_up():  # BR-14
    order = make_order(LINES)
    order.accept(25, datetime(2026, 11, 20, 21, 30))

    with pytest.raises(InvalidStatusTransitionError):
        order.pick_up()
    order.mark_ready()
    with pytest.raises(InvalidStatusTransitionError):
        order.deliver()
    assert order.status is OrderStatus.READY
