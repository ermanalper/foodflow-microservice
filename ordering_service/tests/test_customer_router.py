from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.customer_router import router
from api.error_handlers import add_error_handlers
from dependencies import get_customer_service
from domain.address import Address
from domain.cart_summary import CartSummary
from domain.customer import Customer
from domain.errors import (
    CustomerExistsError,
    CustomerNotFoundError,
    DomainError,
    InvalidEmailError,
    MenuItemNotFoundError,
    PersistenceError,
    RestaurantNotFoundError,
    ServiceUnavailableError,
    UnknownDistrictError,
)
from domain.money import Money
from domain.order_line import OrderLine
from domain.restaurant_info import RestaurantInfo
from domain.services.interfaces.customer_service import CustomerService

BODY = {
    "email": "ayse@example.com",
    "name": "Ayşe",
    "surname": "Yılmaz",
    "district": "Kadıköy",
    "street": "Moda Cad. 1",
}


class FakeCustomerService(CustomerService):
    def __init__(self) -> None:
        self.error: DomainError | None = None
        self.calls = 0

    def register(self, email: str, name: str, surname: str, address: Address) -> Customer:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return Customer(email, name, surname, address)

    def get_customer(self, email: str) -> Customer:
        if self.error is not None:
            raise self.error
        return Customer(email, "Ayşe", "Yılmaz", Address("Kadıköy", "Moda Cad. 1"))

    def view_cart(self, email: str) -> CartSummary:
        return CartSummary(None, [], Money(Decimal(0)))

    def change_quantity(self, email: str, item_id: str, quantity: int) -> CartSummary:
        return self.add_to_cart(email, "R01", item_id, quantity)

    def remove_from_cart(self, email: str, item_id: str) -> CartSummary:
        return self.add_to_cart(email, "R01", f"after {item_id}", 1)

    def clear_cart(self, email: str) -> CartSummary:
        return self.view_cart(email)

    def add_to_cart(self, email: str, restaurant_id: str, item_id: str, quantity: int) -> CartSummary:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return CartSummary(
            RestaurantInfo(restaurant_id, "Usta", "Kadıköy", Money(Decimal("150")), True),
            [OrderLine(item_id, "Lahmacun", Money(Decimal("140.50")), quantity)],
            Money(Decimal("29.00")),
        )


@pytest.fixture
def service() -> FakeCustomerService:
    return FakeCustomerService()


@pytest.fixture
def client(service: FakeCustomerService) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_customer_service] = lambda: service
    add_error_handlers(app)
    return TestClient(app)


def test_register(client: TestClient) -> None:
    response = client.post("/customers", json=BODY)

    assert response.status_code == 201
    assert response.json() == BODY


def test_get_customer(client: TestClient) -> None:
    response = client.get("/customers/ayse@example.com")

    assert response.status_code == 200
    assert response.json() == BODY


def test_unknown_customer_is_404(client: TestClient, service: FakeCustomerService) -> None:
    service.error = CustomerNotFoundError("not found")

    response = client.get("/customers/ayse@example.com")

    assert response.status_code == 404
    assert response.json() == {"detail": "not found"}


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (InvalidEmailError("refused"), 400),
        (UnknownDistrictError("refused"), 400),
        (MenuItemNotFoundError("refused"), 404),
        (RestaurantNotFoundError("refused"), 404),
        (ServiceUnavailableError("refused"), 503),
        (CustomerExistsError("refused"), 409),
    ],
)
def test_refusal_becomes_a_status_code_with_its_message(
    client: TestClient, service: FakeCustomerService, error: DomainError, status_code: int
) -> None:
    service.error = error

    response = client.post("/customers", json=BODY)

    assert response.status_code == status_code
    assert response.json() == {"detail": "refused"}


def test_storage_error_does_not_show_the_file_path(client: TestClient, service: FakeCustomerService) -> None:
    service.error = PersistenceError("Cannot write C:/data/customers.json")

    response = client.post("/customers", json=BODY)

    assert response.status_code == 500
    assert "customers.json" not in response.text


def test_empty_street_is_refused(client: TestClient, service: FakeCustomerService) -> None:  # BR-4
    response = client.post("/customers", json={**BODY, "street": " "})

    assert response.status_code == 400
    assert service.calls == 0


def test_missing_field_is_400_and_names_the_field(client: TestClient, service: FakeCustomerService) -> None:
    response = client.post("/customers", json={key: value for key, value in BODY.items() if key != "email"})

    assert response.status_code == 400
    assert "email" in response.json()["detail"]
    assert service.calls == 0


def test_add_to_cart(client: TestClient) -> None:
    item = {"restaurant_id": "R01", "item_id": "R01-01", "quantity": 2}

    response = client.post("/customers/ayse@example.com/cart/items", json=item)

    assert response.status_code == 200
    assert response.json() == {
        "restaurant_name": "Usta",
        "lines": [
            {"item_id": "R01-01", "name": "Lahmacun", "price": "140.50", "quantity": 2, "line_total": "281.00"}
        ],
        "subtotal": "281.00",
        "delivery_fee": "29.00",
        "total": "310.00",
    }


@pytest.mark.parametrize("change", [{"restaurant_id": ""}, {"quantity": "two"}, {"quantity": 1.5}])
def test_wrong_cart_item_is_400(client: TestClient, service: FakeCustomerService, change: dict[str, object]) -> None:
    item = {"restaurant_id": "R01", "item_id": "R01-01", "quantity": 2} | change

    assert client.post("/customers/ayse@example.com/cart/items", json=item).status_code == 400
    assert service.calls == 0


def test_view_empty_cart(client: TestClient) -> None:
    response = client.get("/customers/ayse@example.com/cart")

    assert response.status_code == 200
    assert response.json() == {
        "restaurant_name": None,
        "lines": [],
        "subtotal": "0",
        "delivery_fee": "0",
        "total": "0",
    }


def test_change_remove_and_clear(client: TestClient) -> None:
    cart = "/customers/ayse@example.com/cart"
    changed = client.patch(f"{cart}/items/R01-01", json={"quantity": 5})
    removed = client.delete(f"{cart}/items/R01-01")
    cleared = client.delete(cart)

    assert [response.status_code for response in (changed, removed, cleared)] == [200, 200, 200]
    assert (changed.json()["lines"][0]["item_id"], changed.json()["lines"][0]["quantity"]) == ("R01-01", 5)
    assert removed.json()["lines"][0]["item_id"] == "after R01-01"
    assert cleared.json()["lines"] == []
