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