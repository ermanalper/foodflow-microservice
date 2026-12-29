"""OrderServiceImpl with a fake of the Catalog service and real JSON files in a temporary folder."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest

from domain.address import Address
from domain.cart import Cart
from domain.cart_line import CartLine
from domain.clients.catalog_client import CatalogClient
from domain.clock import Clock
from domain.customer import Customer
from domain.district_map import DistrictMap
from domain.errors import (
    BelowMinimumBasketError,
    CustomerNotFoundError,
    EmptyCartError,
    PersistenceError,
    ServiceUnavailableError,
)
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.order import Order
from domain.order_status import OrderStatus
from domain.repositories.customer_repository import CustomerRepository
from domain.repositories.order_repository import OrderRepository
from domain.restaurant_info import RestaurantInfo
from domain.services.impl.order_service_impl import OrderServiceImpl
from domain.services.interfaces.order_service import OrderService
from infrastructure.dal.json_customer_repository import JsonCustomerRepository
from infrastructure.dal.json_order_repository import JsonOrderRepository
from domain.clients.delivery_client import DeliveryClient
from domain.courier_info import CourierInfo
from domain.errors import InvalidStatusTransitionError, OrderNotFoundError


EMAIL = "ayse@example.com"
NOW = datetime(2026, 11, 20, 21, 30)
DISTRICTS = DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): 5.2}, same_district_km=2.0)


class FakeCatalogClient(CatalogClient):
    def __init__(self) -> None:
        self.answers = True
        self.price = Money(Decimal("140.00"))

    def get_restaurant(self, restaurant_id: str, at: datetime) -> RestaurantInfo:
        assert at == NOW
        if not self.answers:
            raise ServiceUnavailableError("no answer")
        return RestaurantInfo(restaurant_id, "Kebapçı Mehmet", "Kadıköy", Money(Decimal("150.00")), True)

    def get_menu(self, restaurant_id: str) -> dict[str, MenuItemInfo]:
        return {"R01-01": MenuItemInfo("R01-01", "Lahmacun", self.price, True)}


class FakeDeliveryClient(DeliveryClient):
    def __init__(self):
        self.answers = True
        self.courier = CourierInfo("C01", "Ahmet")
        self.requested_orders = []

    def request_courier(self, order: Order) -> CourierInfo | None:
        self.requested_orders.append(order.order_number)

        if not self.answers:
            raise ServiceUnavailableError("Delivery service unavailable")

        return self.courier


class FixedClock(Clock):
    def now(self) -> datetime:
        return NOW


class FullDiskOrderRepository(JsonOrderRepository):
    def save(self, order: Order) -> None:
        raise PersistenceError("disk full")


@pytest.fixture
def catalog() -> FakeCatalogClient:
    return FakeCatalogClient()


@pytest.fixture
def customers(tmp_path: Path) -> CustomerRepository:
    return JsonCustomerRepository(tmp_path / "customers.json")


@pytest.fixture
def orders(tmp_path: Path) -> OrderRepository:
    return JsonOrderRepository(tmp_path / "orders.json")


@pytest.fixture
def delivery() -> FakeDeliveryClient:
    return FakeDeliveryClient()


@pytest.fixture
def service(customers, orders, catalog, delivery) -> OrderService:
    return OrderServiceImpl(
        customers,
        orders,
        catalog,
        delivery,
        DISTRICTS,
        FixedClock()
    )


def save_customer(customers: CustomerRepository, quantity: int) -> None:
    cart = Cart("R01", [CartLine("R01-01", quantity)]) if quantity else Cart()
    customers.save(Customer(EMAIL, "Ayşe", "Yılmaz", Address("Kadıköy", "Moda Cad. 1"), cart))


def quantity_in_cart(customers: CustomerRepository) -> int:
    customer = customers.get(EMAIL)
    assert customer is not None
    return sum(line.quantity for line in customer.cart.lines)


def test_placed_order_is_saved_and_the_cart_is_emptied(
    service: OrderService, customers: CustomerRepository, orders: OrderRepository
) -> None:  # UC6
    save_customer(customers, 2)

    order = service.place_order(EMAIL)

    saved = orders.get(order.order_number)
    assert saved is not None
    assert saved.status is OrderStatus.PLACED
    assert saved.total() == Money(Decimal("309.00"))  # 2 x 140 + 29
    assert quantity_in_cart(customers) == 0


def test_placed_order_keeps_its_price_when_the_menu_changes(
    service: OrderService, customers: CustomerRepository, orders: OrderRepository, catalog: FakeCatalogClient
) -> None:  # BR-7
    save_customer(customers, 2)
    number = service.place_order(EMAIL).order_number

    catalog.price = Money(Decimal("999.00"))

    saved = orders.get(number)
    assert saved is not None
    assert saved.lines[0].price == Money(Decimal("140.00"))


def test_every_order_gets_a_greater_number(service: OrderService, customers: CustomerRepository) -> None:  # BR-6
    save_customer(customers, 2)
    first = service.place_order(EMAIL)
    save_customer(customers, 2)
    second = service.place_order(EMAIL)

    assert second.order_number > first.order_number


def test_below_the_minimum_basket_nothing_is_saved(
    service: OrderService, customers: CustomerRepository, orders: OrderRepository
) -> None:  # F10, BR-11
    save_customer(customers, 1)

    with pytest.raises(BelowMinimumBasketError):
        service.place_order(EMAIL)
    assert orders.list_by_customer(EMAIL) == []
    assert quantity_in_cart(customers) == 1


def test_empty_cart_is_refused_without_the_catalog(
    service: OrderService, customers: CustomerRepository, catalog: FakeCatalogClient
) -> None:  # BR-4
    save_customer(customers, 0)
    catalog.answers = False

    with pytest.raises(EmptyCartError):
        service.place_order(EMAIL)


def test_unknown_customer(service: OrderService) -> None:
    with pytest.raises(CustomerNotFoundError):
        service.place_order(EMAIL)


def test_nothing_is_saved_if_the_catalog_does_not_answer(
    service: OrderService, customers: CustomerRepository, orders: OrderRepository, catalog: FakeCatalogClient
) -> None:
    save_customer(customers, 2)
    catalog.answers = False

    with pytest.raises(ServiceUnavailableError):
        service.place_order(EMAIL)
    assert orders.list_by_customer(EMAIL) == []
    assert quantity_in_cart(customers) == 2


def test_cart_is_kept_if_the_order_cannot_be_saved(
    customers: CustomerRepository, catalog: FakeCatalogClient, tmp_path: Path
) -> None:
    save_customer(customers, 2)
    broken = FullDiskOrderRepository(tmp_path / "orders.json")

    with pytest.raises(PersistenceError):
        OrderServiceImpl(customers, broken, catalog, FakeDeliveryClient(), DISTRICTS, FixedClock()).place_order(EMAIL)
    assert quantity_in_cart(customers) == 2

def test_list_customer_orders(
        service: OrderService, customers: CustomerRepository
) -> None:
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    result = service.list_customer_orders(EMAIL)

    assert len(result) == 1
    assert result[0].order_number == order.order_number


def test_list_orders_when_customer_has_no_orders(
        service: OrderService, customers: CustomerRepository
) -> None:
    save_customer(customers, 0)

    assert service.list_customer_orders(EMAIL) == []


def test_list_orders_for_unknown_customer(
        service: OrderService
) -> None:
    with pytest.raises(CustomerNotFoundError):
        service.list_customer_orders(EMAIL)


def test_accept_with_courier(service, customers, orders, delivery):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    service.accept("R01", order.order_number, 25)

    saved = orders.get(order.order_number)

    assert saved.status is OrderStatus.ACCEPTED
    assert saved.courier == delivery.courier
    assert saved.prep_minutes == 25
    assert delivery.requested_orders == [order.order_number]


def test_accept_without_courier(service, customers, orders, delivery):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)
    delivery.courier = None

    service.accept("R01", order.order_number, 25)

    saved = orders.get(order.order_number)

    assert saved.status is OrderStatus.ACCEPTED
    assert saved.courier is None


def test_delivery_failure_keeps_order_placed(
        service, customers, orders, delivery
):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)
    delivery.answers = False

    with pytest.raises(ServiceUnavailableError):
        service.accept("R01", order.order_number, 25)

    saved = orders.get(order.order_number)

    assert saved.status is OrderStatus.PLACED
    assert saved.courier is None
    assert saved.prep_minutes is None


def test_another_owner_cannot_accept(service, customers, delivery):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    with pytest.raises(OrderNotFoundError):
        service.accept("R99", order.order_number, 25)

    assert delivery.requested_orders == []


def test_reject_order_is_saved(service, customers, orders):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    service.reject("R01", order.order_number, "Out of stock")

    assert orders.get(order.order_number).status is OrderStatus.REJECTED


def test_ready_order_is_saved(service, customers, orders):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    service.accept("R01", order.order_number, 20)
    service.mark_ready("R01", order.order_number)

    assert orders.get(order.order_number).status is OrderStatus.READY


def test_customer_can_cancel(service, customers, orders):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    service.cancel(EMAIL, order.order_number)

    assert orders.get(order.order_number).status is OrderStatus.CANCELLED


def test_another_customer_cannot_cancel(service, customers):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    with pytest.raises(OrderNotFoundError):
        service.cancel("other@example.com", order.order_number)


def test_list_restaurant_orders(service, customers):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    assert len(service.list_restaurant_orders("R01")) == 1
    assert len(service.list_restaurant_orders("R01", OrderStatus.PLACED)) == 1

    service.accept("R01", order.order_number, 20)

    assert service.list_restaurant_orders("R01", OrderStatus.PLACED) == []
    assert len(service.list_restaurant_orders("R01")) == 1
    assert service.list_restaurant_orders("R99") == []


def test_waiting_order_gets_its_courier_later(service, customers, orders, delivery):  # BR-15
    save_customer(customers, 2)
    number = service.place_order(EMAIL).order_number
    delivery.courier = None
    service.accept("R01", number, 25)

    service.assign_courier(number, CourierInfo("C02", "Elif"))

    assert orders.get(number).courier == CourierInfo("C02", "Elif")


def test_courier_is_refused_for_a_placed_or_unknown_order(service, customers, orders):
    save_customer(customers, 2)
    number = service.place_order(EMAIL).order_number

    with pytest.raises(InvalidStatusTransitionError):
        service.assign_courier(number, CourierInfo("C02", "Elif"))
    with pytest.raises(OrderNotFoundError):
        service.assign_courier(9999, CourierInfo("C02", "Elif"))
    assert orders.get(number).courier is None


def test_picked_up_and_delivered_order_is_saved(service, customers, orders):  # BR-14
    save_customer(customers, 2)
    number = service.place_order(EMAIL).order_number
    service.accept("R01", number, 25)

    with pytest.raises(InvalidStatusTransitionError):
        service.pick_up(number)
    service.mark_ready("R01", number)

    service.pick_up(number)
    assert orders.get(number).status is OrderStatus.PICKED_UP
    service.deliver(number)
    assert orders.get(number).status is OrderStatus.DELIVERED


def test_unknown_order_cannot_be_picked_up_or_delivered(service):
    for change in (service.pick_up, service.deliver):
        with pytest.raises(OrderNotFoundError):
            change(9999)

def test_get_order(service, customers):
    save_customer(customers, 2)
    order = service.place_order(EMAIL)

    result = service.get_order(order.order_number)

    assert result.order_number == order.order_number
    assert result.status is OrderStatus.PLACED


def test_get_unknown_order(service):
    with pytest.raises(OrderNotFoundError):
        service.get_order(9999)