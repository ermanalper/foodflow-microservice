import logging
import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import dependencies
import main
from api.courier_router import router
from api.error_handlers import add_error_handlers
from api.request_logging import add_request_logging
from dependencies import DATA_DIR, get_courier_service
from domain.clients.ordering_client import OrderingClient
from domain.clock import Clock
from domain.courier import Courier
from domain.courier_dispatcher import CourierDispatcher
from domain.errors import PersistenceError, ServiceUnavailableError
from domain.services.impl.courier_service_impl import CourierServiceImpl
from infrastructure.dal.json_courier_repository import JsonCourierRepository
from infrastructure.dal.json_district_repository import JsonDistrictRepository
from infrastructure.dal.json_job_queue_repository import JsonJobQueueRepository
from infrastructure.logging_config import close_file_handlers, configure_logging

TIMESTAMP_PATTERN = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}"


class FixedClock(Clock):
    def now(self) -> datetime:
        return datetime(2026, 11, 20, 21, 30)


class FakeOrderingClient(OrderingClient):
    def assign_courier(self, order_number: int, courier_id: str, courier_name: str) -> None:
        pass

    def mark_picked_up(self, order_number: int) -> None:
        pass

    def mark_delivered(self, order_number: int) -> None:
        pass

    def get_order_status(self, order_number: int) -> str:
        return "ACCEPTED"


@pytest.fixture
def log_file(tmp_path: Path) -> Iterator[Path]:
    path = tmp_path / "state" / "delivery.log"
    logger = configure_logging(path)
    yield path
    close_file_handlers(logger)


@pytest.fixture
def couriers_state(tmp_path: Path) -> Path:
    return tmp_path / "couriers.json"


@pytest.fixture
def client(tmp_path: Path, couriers_state: Path, log_file: Path) -> TestClient:
    couriers = JsonCourierRepository(DATA_DIR / "couriers.json", couriers_state)
    queue = JsonJobQueueRepository(tmp_path / "job_queue.json")
    dispatcher = CourierDispatcher(JsonDistrictRepository(DATA_DIR / "districts.json").load())
    service = CourierServiceImpl(couriers, queue, dispatcher, FakeOrderingClient(), FixedClock())

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_courier_service] = lambda: service
    add_request_logging(app)
    add_error_handlers(app)
    return TestClient(app)


def test_successful_request_is_logged_with_timestamp(client: TestClient, log_file: Path) -> None:
    response = client.post("/couriers/C01/online")

    assert response.status_code == 200
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert re.match(rf"{TIMESTAMP_PATTERN} INFO api\.request_logging: POST /couriers/C01/online -> 200$", lines[0])


def test_wrong_pin_refusal_is_logged_without_leaking_pin(client: TestClient, log_file: Path) -> None:
    response = client.post("/couriers/login", json={"courier_id": "C01", "pin": "9999"})

    assert response.status_code == 400
    content = log_file.read_text(encoding="utf-8")
    assert "WARNING api.error_handlers: Refused POST /couriers/login (400): Wrong courier id or PIN." in content
    assert "INFO api.request_logging: POST /couriers/login -> 400" in content
    assert "9999" not in content


def test_business_rule_refusal_is_logged_with_reason(client: TestClient, log_file: Path) -> None:
    assert client.post("/couriers/C01/online").status_code == 200
    assignment = client.post(
        "/assignments",
        json={
            "order_number": 1001,
            "restaurant_name": "Kebapçı Mehmet",
            "restaurant_district": "Kadıköy",
            "delivery_district": "Kadıköy",
            "delivery_street": "Moda Cad. 1",
        },
    )
    assert assignment.status_code == 200

    response = client.post("/couriers/C01/offline")

    assert response.status_code == 409
    content = log_file.read_text(encoding="utf-8")
    assert "WARNING api.error_handlers: Refused POST /couriers/C01/offline (409):" in content
    assert "INFO api.request_logging: POST /couriers/C01/offline -> 409" in content


def test_not_found_refusal_is_logged(client: TestClient, log_file: Path) -> None:
    response = client.post("/couriers/C99/online")

    assert response.status_code == 404
    content = log_file.read_text(encoding="utf-8")
    assert "WARNING api.error_handlers: Refused POST /couriers/C99/online (404):" in content
    assert "INFO api.request_logging: POST /couriers/C99/online -> 404" in content


def test_validation_error_is_logged_as_refusal(client: TestClient, log_file: Path) -> None:
    response = client.post("/couriers/login", json={})

    assert response.status_code == 400
    content = log_file.read_text(encoding="utf-8")
    assert "WARNING api.error_handlers: Refused POST /couriers/login (400):" in content
    assert "INFO api.request_logging: POST /couriers/login -> 400" in content


def test_storage_error_is_logged_with_details(
    client: TestClient, couriers_state: Path, log_file: Path
) -> None:
    couriers_state.write_text("{", encoding="utf-8")

    response = client.post("/couriers/C01/online")

    assert response.status_code == 500
    assert response.json() == {"detail": "The data could not be read or saved."}
    content = log_file.read_text(encoding="utf-8")
    assert "ERROR api.error_handlers: POST /couriers/C01/online:" in content
    assert str(couriers_state) in content


def test_configuring_logging_twice_does_not_duplicate_lines(client: TestClient, log_file: Path) -> None:
    configure_logging(log_file)

    response = client.post("/couriers/C01/online")

    assert response.status_code == 200
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1


def test_turkish_characters_are_written_as_utf8(client: TestClient, log_file: Path) -> None:
    response = client.post("/couriers/Şişli/online")

    assert response.status_code == 404
    content = log_file.read_text(encoding="utf-8")
    assert "Şişli" in content


def test_restart_preserves_previous_log_lines(client: TestClient, log_file: Path) -> None:
    assert client.post("/couriers/C01/online").status_code == 200
    configure_logging(log_file)
    assert client.post("/couriers/C01/offline").status_code == 200

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert "POST /couriers/C01/online -> 200" in lines[0]
    assert "POST /couriers/C01/offline -> 200" in lines[1]


def test_service_unavailable_refusal_is_logged(tmp_path: Path, log_file: Path) -> None:
    class UnavailableCourierService(CourierServiceImpl):
        def go_online(self, courier_id: str) -> Courier:
            raise ServiceUnavailableError("The ordering service is not available now.")

    couriers = JsonCourierRepository(DATA_DIR / "couriers.json", tmp_path / "couriers.json")
    queue = JsonJobQueueRepository(tmp_path / "job_queue.json")
    dispatcher = CourierDispatcher(JsonDistrictRepository(DATA_DIR / "districts.json").load())
    service = UnavailableCourierService(couriers, queue, dispatcher, FakeOrderingClient(), FixedClock())

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_courier_service] = lambda: service
    add_request_logging(app)
    add_error_handlers(app)

    response = TestClient(app).post("/couriers/C01/online")

    assert response.status_code == 503
    content = log_file.read_text(encoding="utf-8")
    assert (
        "WARNING api.error_handlers: Refused POST /couriers/C01/online (503): "
        "The ordering service is not available now." in content
    )
    assert "INFO api.request_logging: POST /couriers/C01/online -> 503" in content


def test_startup_persistence_error_is_logged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail() -> None:
        raise PersistenceError("damaged courier file")

    monkeypatch.setattr(dependencies, "DATA_DIR", tmp_path)
    monkeypatch.setattr(dependencies, "get_courier_service", fail)

    with pytest.raises(PersistenceError):
        with TestClient(main.app):
            pass

    log_path = tmp_path / "state" / "delivery.log"
    assert "ERROR api: Startup failed: damaged courier file" in log_path.read_text(encoding="utf-8")
    assert not any(isinstance(handler, logging.FileHandler) for handler in logging.getLogger("api").handlers)
