from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.error_handlers import add_error_handlers
from api.order_router import router
from dependencies import get_order_service
from domain.address import Address
from domain.cash_payment import CashPayment
from domain.errors import (
    BelowMinimumBasketError,
    CustomerNotFoundError,
    DomainError,
    EmptyCartError,
    ItemUnavailableError,
    RestaurantClosedError,
    ServiceUnavailableError,
)
from domain.money import Money
from domain.order import Order
from domain.order_line import OrderLine
from domain.restaurant_info import RestaurantInfo
from domain.services.interfaces.order_service import OrderService
from datetime import datetime

from domain.order_status import OrderStatus
from domain.errors import (
    OrderNotFoundError,
    InvalidPrepTimeError,
    MissingRejectionReasonError,
    InvalidStatusTransitionError,
)

class FakeOrderService(OrderService):
    def __init__(self) -> None:
        self.error: DomainError | None = None
        self.listed_orders: list[Order] = []

    def place_order(self, email: str) -> Order:
        if self.error is not None:
            raise self.error
        return Order(
            order_number=1001,
            customer_email=email,
            delivery_address=Address("Kadıköy", "Moda Cad. 1"),
            restaurant=RestaurantInfo("R01", "Kebapçı Mehmet", "Kadıköy", Money(Decimal("150.00")), True),
            lines=[OrderLine("R01-01", "Lahmacun", Money(Decimal("140.00")), 2)],
            delivery_fee=Money(Decimal("29.00")),
            payment_method=CashPayment(),
        )
    def list_customer_orders(self, email: str) -> list[Order]:
        if self.error is not None:
            raise self.error
        return self.listed_orders
    def list_restaurant_orders(self, restaurant_id, status=None):
        if self.error is not None:
            raise self.error

        return [
            order for order in self.listed_orders
            if order.restaurant_id == restaurant_id
               and (order.status == status if status is not None
                    else order.is_open())
        ]

    def accept(self, restaurant_id, order_number, prep_minutes):
        order = self.place_order("ayse@example.com")
        order.accept(prep_minutes, datetime(2026, 11, 20, 21, 30))
        return order

    def reject(self, restaurant_id, order_number, reason):
        order = self.place_order("ayse@example.com")
        order.reject(reason)
        return order

    def mark_ready(self, restaurant_id, order_number):
        order = self.place_order("ayse@example.com")
        order.accept(25, datetime(2026, 11, 20, 21, 30))
        order.mark_ready()
        return order

    def cancel(self, email, order_number):
        order = self.place_order(email)
        order.cancel()
        return order

    def assign_courier(self, order_number, courier):
        order = self.place_order("ayse@example.com")
        order.accept(25, datetime(2026, 11, 20, 21, 30))
        order.assign_courier(courier)
        return order

    def pick_up(self, order_number):
        order = self.mark_ready("R01", order_number)
        order.pick_up()
        return order

    def deliver(self, order_number):
        order = self.pick_up(order_number)
        order.deliver()
        return order

    def get_order(self, order_number: int) -> Order:
        if self.error is not None:
            raise self.error

        for order in self.listed_orders:
            if order.order_number == order_number:
                return order

        raise OrderNotFoundError(
            f"Order {order_number} is not found."
        )

@pytest.fixture
def service() -> FakeOrderService:
    return FakeOrderService()


@pytest.fixture
def client(service: FakeOrderService) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_order_service] = lambda: service
    add_error_handlers(app)
    return TestClient(app)


def test_place_order_answers_with_the_receipt(client: TestClient) -> None:
    response = client.post("/customers/ayse@example.com/orders")

    assert response.status_code == 201
    assert response.json() == {
        "order_number": 1001,
        "status": "PLACED",
        "restaurant_name": "Kebapçı Mehmet",
        "district": "Kadıköy",
        "street": "Moda Cad. 1",
        "lines": [
            {"item_id": "R01-01", "name": "Lahmacun", "price": "140.00", "quantity": 2, "line_total": "280.00"}
        ],
        "subtotal": "280.00",
        "delivery_fee": "29.00",
        "total": "309.00",
        "payment_method": "cash on delivery",
        "prep_minutes": None,
        "rejection_reason": None,
        "courier_id": None,
        "courier_name": None,
    }


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (CustomerNotFoundError("refused"), 404),
        (EmptyCartError("refused"), 409),
        (BelowMinimumBasketError("refused"), 409),
        (RestaurantClosedError("refused"), 409),
        (ItemUnavailableError("refused"), 409),
        (ServiceUnavailableError("refused"), 503),
    ],
)
def test_refusal_becomes_a_status_code_with_its_message(
    client: TestClient, service: FakeOrderService, error: DomainError, status_code: int
) -> None:
    service.error = error

    response = client.post("/customers/ayse@example.com/orders")

    assert response.status_code == status_code
    assert response.json() == {"detail": "refused"}

def test_list_customer_orders(
        client: TestClient, service: FakeOrderService
) -> None:
    service.listed_orders = [
        service.place_order("ayse@example.com")
    ]

    response = client.get("/customers/ayse@example.com/orders")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["order_number"] == 1001
    assert response.json()[0]["courier_name"] is None


def test_list_customer_orders_empty(client: TestClient) -> None:
    response = client.get("/customers/ayse@example.com/orders")

    assert response.status_code == 200
    assert response.json() == []


def test_list_customer_orders_not_found(
        client: TestClient, service: FakeOrderService
) -> None:
    service.error = CustomerNotFoundError("Customer not found")

    response = client.get("/customers/unknown@example.com/orders")

    assert response.status_code == 404

@pytest.mark.parametrize("action, body, expected", [
    (
            "accept",
            {"restaurant_id": "R01", "prep_minutes": 25},
            "ACCEPTED"
    ),
    (
            "reject",
            {"restaurant_id": "R01", "reason": "Out of stock"},
            "REJECTED"
    ),
    (
            "ready",
            {"restaurant_id": "R01"},
            "READY"
    ),
    (
            "cancel",
            {"email": "ayse@example.com"},
            "CANCELLED"
    )
])
def test_order_actions(client, action, body, expected):
    response = client.post(
        f"/orders/1001/{action}",
        json=body
    )

    assert response.status_code == 200
    assert response.json()["status"] == expected


@pytest.mark.parametrize("error, expected", [
    (OrderNotFoundError("Not found"), 404),
    (InvalidPrepTimeError("Invalid time"), 400),
    (MissingRejectionReasonError("Missing reason"), 400),
    (InvalidStatusTransitionError("Invalid status"), 409),
    (ServiceUnavailableError("Delivery unavailable"), 503)
])
def test_order_action_errors(client, service, error, expected):
    service.error = error

    response = client.post(
        "/orders/1001/accept",
        json={"restaurant_id": "R01", "prep_minutes": 25}
    )

    assert response.status_code == expected


def test_list_new_restaurant_orders(client, service):
    service.listed_orders = [
        service.place_order("ayse@example.com")
    ]

    response = client.get("/restaurants/R01/orders?status=PLACED")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "PLACED"


def test_delivery_assigns_a_courier(client):
    response = client.post(
        "/orders/1001/courier",
        json={"courier_id": "C01", "courier_name": "Ahmet Şimşek"}
    )

    assert response.status_code == 200
    assert response.json()["courier_id"] == "C01"
    assert response.json()["courier_name"] == "Ahmet Şimşek"


@pytest.mark.parametrize("path, status", [("picked-up", "PICKED_UP"), ("delivered", "DELIVERED")])
def test_delivery_changes_the_status(client, path, status):
    response = client.post(f"/orders/1001/{path}")

    assert response.status_code == 200
    assert response.json()["status"] == status

def test_get_order(client, service):
    service.listed_orders = [
        service.place_order("ayse@example.com")
    ]

    response = client.get("/orders/1001")

    assert response.status_code == 200
    assert response.json()["order_number"] == 1001
    assert response.json()["status"] == "PLACED"


def test_get_order_not_found(client):
    response = client.get("/orders/9999")

    assert response.status_code == 404
