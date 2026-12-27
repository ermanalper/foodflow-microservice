import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from domain.address import Address
from domain.cash_payment import CashPayment
from domain.courier_info import CourierInfo
from domain.errors import PersistenceError
from domain.money import Money
from domain.order import Order
from domain.order_line import OrderLine
from domain.order_status import OrderStatus
from domain.restaurant_info import RestaurantInfo
from infrastructure.dal.json_order_repository import JsonOrderRepository


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "state" / "orders.json"


def make_order(
    order_number: int = 1001, email: str = "ayse@example.com", restaurant_id: str = "R01", **state: Any
) -> Order:
    return Order(
        order_number=order_number,
        customer_email=email,
        delivery_address=Address("Kadıköy", "Moda Cad. 1"),
        restaurant=RestaurantInfo(restaurant_id, "Kebapçı", "Üsküdar", Money(Decimal("150.00")), True),
        lines=[OrderLine("R01-01", "Lahmacun", Money(Decimal("140.10")), 2)],
        delivery_fee=Money(Decimal("57.00")),
        payment_method=CashPayment(),
        **state,
    )


def load(repository: JsonOrderRepository, order_number: int = 1001) -> Order:
    order = repository.get(order_number)
    assert order is not None
    return order


def test_new_order_survives_a_restart(path: Path) -> None:  # BR-18
    JsonOrderRepository(path).save(make_order())

    order = load(JsonOrderRepository(path))
    assert order.customer_email == "ayse@example.com"
    assert order.delivery_address == Address("Kadıköy", "Moda Cad. 1")
    assert (order.restaurant_id, order.restaurant_name, order.restaurant_district) == ("R01", "Kebapçı", "Üsküdar")
    assert order.lines == [OrderLine("R01-01", "Lahmacun", Money(Decimal("140.10")), 2)]
    assert order.total() == Money(Decimal("337.20"))
    assert order.payment_method.display_name() == "cash on delivery"
    assert order.status is OrderStatus.PLACED
    assert (order.accepted_at, order.prep_minutes, order.rejection_reason, order.courier) == (None, None, None, None)


def test_status_and_courier_survive_a_restart(path: Path) -> None:  # BR-18
    accepted_at = datetime(2026, 11, 20, 21, 35)
    courier = CourierInfo("C01", "Ahmet Şimşek")
    repository = JsonOrderRepository(path)
    repository.save(
        make_order(1001, status=OrderStatus.READY, accepted_at=accepted_at, prep_minutes=20, courier=courier)
    )
    repository.save(make_order(1002, status=OrderStatus.REJECTED, rejection_reason="No bread"))

    restarted = JsonOrderRepository(path)
    ready = load(restarted, 1001)
    assert (ready.status, ready.accepted_at, ready.prep_minutes, ready.courier) == (
        OrderStatus.READY,
        accepted_at,
        20,
        courier,
    )
    rejected = load(restarted, 1002)
    assert (rejected.status, rejected.rejection_reason) == (OrderStatus.REJECTED, "No bread")


def test_order_numbers_increase_and_are_never_given_twice(path: Path) -> None:  # BR-6
    repository = JsonOrderRepository(path)
    assert repository.next_order_number() == 1001
    assert repository.next_order_number() == 1002  # 1001 is not saved yet, but it is taken

    repository.save(make_order(1002))
    assert JsonOrderRepository(path).next_order_number() == 1003


def test_unknown_order_gives_none(path: Path) -> None:
    assert JsonOrderRepository(path).get(1001) is None


def test_orders_are_listed_by_customer_and_by_restaurant(path: Path) -> None:
    repository = JsonOrderRepository(path)
    repository.save(make_order(1001, "ayse@example.com", "R01"))
    repository.save(make_order(1002, "ali@example.com", "R01"))
    repository.save(make_order(1003, "ayse@example.com", "R02"))

    assert [order.order_number for order in repository.list_by_customer("ayse@example.com")] == [1001, 1003]
    assert [order.order_number for order in repository.list_by_restaurant("R01")] == [1001, 1002]


def file_with(**changes: Any) -> str:
    order = {
        "orderNumber": 1001,
        "customerEmail": "ayse@example.com",
        "deliveryAddress": {"district": "Kadıköy", "street": "Moda Cad. 1"},
        "restaurant": {"id": "R01", "name": "Kebapçı", "district": "Üsküdar"},
        "lines": [{"itemId": "R01-01", "name": "Lahmacun", "price": "140.00", "quantity": 2}],
        "deliveryFee": "57.00",
        "paymentMethod": "cash on delivery",
        "status": "PLACED",
        "acceptedAt": None,
        "prepMinutes": None,
        "rejectionReason": None,
        "courier": None,
    }
    return json.dumps({"orders": [{**order, **changes}]})


def test_reads_the_file_format(path: Path) -> None:
    path.parent.mkdir()
    path.write_text(file_with(), encoding="utf-8")

    assert load(JsonOrderRepository(path)).total() == Money(Decimal("337.00"))


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{ not json",
        "{}",
        json.dumps({"orders": [{"orderNumber": 1001}]}),
        json.dumps({"orders": json.loads(file_with())["orders"] * 2}),
        file_with(status="LOST"),
        file_with(deliveryFee="free"),
        file_with(paymentMethod="gold"),
        file_with(lines=[]),
    ],
)
def test_damaged_file_is_refused_at_start_and_kept(path: Path, content: str) -> None:  # BR-18
    path.parent.mkdir()
    path.write_text(content, encoding="utf-8")

    with pytest.raises(PersistenceError):
        JsonOrderRepository(path)
    assert path.read_text(encoding="utf-8") == content
