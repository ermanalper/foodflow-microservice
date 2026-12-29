import logging
import re
from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import dependencies
import main
from api import customer_router, order_router
from api.error_handlers import add_error_handlers
from api.request_logging import add_request_logging
from dependencies import get_customer_service, get_order_service
from domain.clients.catalog_client import CatalogClient
from domain.clients.delivery_client import DeliveryClient
from domain.clock import Clock
from domain.courier_info import CourierInfo
from domain.district_map import DistrictMap
from domain.errors import PersistenceError, ServiceUnavailableError
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.order import Order
from domain.restaurant_info import RestaurantInfo
from domain.services.impl.customer_service_impl import CustomerServiceImpl
from domain.services.impl.order_service_impl import OrderServiceImpl
from infrastructure.dal.json_customer_repository import JsonCustomerRepository
from infrastructure.dal.json_order_repository import JsonOrderRepository
from infrastructure.logging_config import close_file_handlers, configure_logging

TIMESTAMP_PATTERN = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}"
EMAIL = "ayse@example.com"


class FixedClock(Clock):
    def now(self) -> datetime:
        return datetime(2026, 11, 20, 21, 30)


class FakeCatalogClient(CatalogClient):
    def __init__(self) -> None:
        self.answers = True

    def get_restaurant(self, restaurant_id: str, at: datetime) -> RestaurantInfo:
        if not self.answers:
            raise ServiceUnavailableError("The restaurant service is not available now.")
        return RestaurantInfo(restaurant_id, "Kebapçı Mehmet", "Kadıköy", Money(Decimal("150.00")), True)

    def get_menu(self, restaurant_id: str) -> dict[str, MenuItemInfo]:
        if not self.answers:
            raise ServiceUnavailableError("The restaurant service is not available now.")
        return {"R01-01": MenuItemInfo("R01-01", "Lahmacun", Money(Decimal("140.00")), True)}


class FakeDeliveryClient(DeliveryClient):
    def request_courier(self, order: Order) -> CourierInfo | None:
        return CourierInfo("C01", "Ahmet Kaya")


@pytest.fixture
def log_file(tmp_path: Path) -> Iterator[Path]:
    path = tmp_path / "state" / "ordering.log"
    logger = configure_logging(path)
    yield path
    close_file_handlers(logger)


@pytest.fixture
def customers_state(tmp_path: Path) -> Path:
    return tmp_path / "customers.json"


@pytest.fixture
def catalog() -> FakeCatalogClient:
    return FakeCatalogClient()


@pytest.fixture
def client(tmp_path: Path, customers_state: Path, catalog: FakeCatalogClient, log_file: Path) -> TestClient:
    customers = JsonCustomerRepository(customers_state)
    orders = JsonOrderRepository(tmp_path / "orders.json")
    districts = DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): 5.2}, same_district_km=2.0)
    clock = FixedClock()
    customer_service = CustomerServiceImpl(customers, catalog, districts, clock)
    order_service = OrderServiceImpl(customers, orders, catalog, FakeDeliveryClient(), districts, clock)

    app = FastAPI()
    app.include_router(customer_router.router)
    app.include_router(order_router.router)
    app.dependency_overrides[get_customer_service] = lambda: customer_service
    app.dependency_overrides[get_order_service] = lambda: order_service
    add_request_logging(app)
    add_error_handlers(app)
    return TestClient(app)


def register_customer(client: TestClient) -> None:
    response = client.post(
        "/customers",
        json={
            "email": EMAIL,
            "name": "Ayşe",
            "surname": "Yılmaz",
            "district": "Kadıköy",
            "street": "Moda Cad. 1",
        },
    )
    assert response.status_code == 201


def test_successful_request_is_logged_with_timestamp(client: TestClient, log_file: Path) -> None:
    register_customer(client)

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert re.match(rf"{TIMESTAMP_PATTERN} INFO api\.request_logging: POST /customers -> 201$", lines[0])


def test_business_rule_refusal_is_logged_with_reason(client: TestClient, log_file: Path) -> None:
    register_customer(client)

    response = client.post(f"/customers/{EMAIL}/orders")

    assert response.status_code == 409
    content = log_file.read_text(encoding="utf-8")
    assert f"WARNING api.error_handlers: Refused POST /customers/{EMAIL}/orders (409): Your cart is empty." in content
    assert f"INFO api.request_logging: POST /customers/{EMAIL}/orders -> 409" in content


def test_service_unavailable_refusal_is_logged(
    client: TestClient, catalog: FakeCatalogClient, log_file: Path
) -> None:
    register_customer(client)
    catalog.answers = False

    response = client.post(
        f"/customers/{EMAIL}/cart/items",
        json={"restaurant_id": "R01", "item_id": "R01-01", "quantity": 1},
    )

    assert response.status_code == 503
    content = log_file.read_text(encoding="utf-8")
    assert (
        f"WARNING api.error_handlers: Refused POST /customers/{EMAIL}/cart/items (503): "
        "The restaurant service is not available now." in content
    )
    assert f"INFO api.request_logging: POST /customers/{EMAIL}/cart/items -> 503" in content


def test_validation_error_is_logged_as_refusal(client: TestClient, log_file: Path) -> None:
    response = client.post("/customers", json={"email": EMAIL})

    assert response.status_code == 400
    content = log_file.read_text(encoding="utf-8")
    assert "WARNING api.error_handlers: Refused POST /customers (400):" in content
    assert "INFO api.request_logging: POST /customers -> 400" in content


def test_storage_error_is_logged_with_details(
    client: TestClient, customers_state: Path, log_file: Path
) -> None:
    customers_state.write_text("{", encoding="utf-8")

    response = client.get(f"/customers/{EMAIL}")

    assert response.status_code == 500
    assert response.json() == {"detail": "The data could not be read or saved."}
    content = log_file.read_text(encoding="utf-8")
    assert f"ERROR api.error_handlers: GET /customers/{EMAIL}:" in content
    assert str(customers_state) in content


def test_configuring_logging_twice_does_not_duplicate_lines(client: TestClient, log_file: Path) -> None:
    configure_logging(log_file)
    register_customer(client)

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1


def test_turkish_characters_are_written_as_utf8(client: TestClient, log_file: Path) -> None:
    response = client.post(
        "/customers",
        json={
            "email": EMAIL,
            "name": "Ayşe",
            "surname": "Yılmaz",
            "district": "Şişli",
            "street": "Halaskargazi Cad. 1",
        },
    )

    assert response.status_code == 400
    content = log_file.read_text(encoding="utf-8")
    assert "We do not deliver to Şişli." in content


def test_restart_preserves_previous_log_lines(client: TestClient, log_file: Path) -> None:
    register_customer(client)
    configure_logging(log_file)
    assert client.get(f"/customers/{EMAIL}").status_code == 200

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert "POST /customers -> 201" in lines[0]
    assert f"GET /customers/{EMAIL} -> 200" in lines[1]


def test_startup_persistence_error_is_logged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail() -> None:
        raise PersistenceError("damaged order file")

    monkeypatch.setattr(dependencies, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "_init_services", fail)

    with pytest.raises(PersistenceError):
        with TestClient(main.app):
            pass

    log_path = tmp_path / "state" / "ordering.log"
    assert "ERROR api: Startup failed: damaged order file" in log_path.read_text(encoding="utf-8")
    assert not any(isinstance(handler, logging.FileHandler) for handler in logging.getLogger("api").handlers)
