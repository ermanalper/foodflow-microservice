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
from api.error_handlers import add_error_handlers
from api.request_logging import add_request_logging
from api.restaurant_router import router
from dependencies import DATA_DIR, get_restaurant_service
from domain.clock import Clock
from domain.errors import PersistenceError
from domain.services.impl.restaurant_service_impl import RestaurantServiceImpl
from infrastructure.dal.json_restaurant_repository import JsonRestaurantRepository
from infrastructure.logging_config import close_file_handlers, configure_logging

TIMESTAMP_PATTERN = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}"


class FixedClock(Clock):
    def now(self) -> datetime:
        return datetime(2026, 11, 23, 10, 30)


@pytest.fixture
def log_file(tmp_path: Path) -> Iterator[Path]:
    path = tmp_path / "state" / "catalog.log"
    logger = configure_logging(path)
    yield path
    close_file_handlers(logger)


@pytest.fixture
def state(tmp_path: Path) -> Path:
    return tmp_path / "restaurants.json"


@pytest.fixture
def client(state: Path, log_file: Path) -> TestClient:
    repository = JsonRestaurantRepository(DATA_DIR / "restaurants.json", state)
    service = RestaurantServiceImpl(repository, FixedClock())
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_restaurant_service] = lambda: service
    add_request_logging(app)
    add_error_handlers(app)
    return TestClient(app)


def test_successful_request_is_logged_with_timestamp(client: TestClient, log_file: Path) -> None:
    response = client.get("/restaurants", params={"cuisine": "Turkish"})

    assert response.status_code == 200
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert re.match(
        rf"{TIMESTAMP_PATTERN} INFO api\.request_logging: GET /restaurants\?cuisine=Turkish -> 200$",
        lines[0],
    )


def test_domain_refusal_is_logged_with_reason(client: TestClient, log_file: Path) -> None:
    response = client.get("/restaurants/R99")

    assert response.status_code == 404
    content = log_file.read_text(encoding="utf-8")
    assert "WARNING api.error_handlers: Refused GET /restaurants/R99 (404): There is no restaurant R99." in content
    assert "INFO api.request_logging: GET /restaurants/R99 -> 404" in content


def test_validation_error_is_logged_as_refusal(client: TestClient, log_file: Path) -> None:
    response = client.get("/restaurants/R01/open", params={"at": "noon"})

    assert response.status_code == 400
    content = log_file.read_text(encoding="utf-8")
    assert "WARNING api.error_handlers: Refused GET /restaurants/R01/open (400):" in content
    assert "INFO api.request_logging: GET /restaurants/R01/open?at=noon -> 400" in content


def test_storage_error_is_logged_with_details(client: TestClient, state: Path, log_file: Path) -> None:
    state.write_text("{", encoding="utf-8")

    response = client.get("/restaurants")

    assert response.status_code == 500
    assert response.json() == {"detail": "The data could not be read or saved."}
    content = log_file.read_text(encoding="utf-8")
    assert "ERROR api.error_handlers: GET /restaurants:" in content
    assert str(state) in content


def test_configuring_logging_twice_does_not_duplicate_lines(client: TestClient, log_file: Path) -> None:
    configure_logging(log_file)

    response = client.get("/restaurants")

    assert response.status_code == 200
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1


def test_turkish_characters_are_written_as_utf8(client: TestClient, log_file: Path) -> None:
    response = client.get("/restaurants/Kadıköy")

    assert response.status_code == 404
    content = log_file.read_text(encoding="utf-8")
    assert "There is no restaurant Kadıköy." in content


def test_restart_preserves_previous_log_lines(client: TestClient, log_file: Path) -> None:
    assert client.get("/restaurants").status_code == 200
    configure_logging(log_file)
    assert client.get("/restaurants/R01").status_code == 200

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert "GET /restaurants -> 200" in lines[0]
    assert "GET /restaurants/R01 -> 200" in lines[1]


def test_wrong_owner_pin_refusal_is_logged_without_leaking_pin(client: TestClient, log_file: Path) -> None:
    response = client.post("/owners/login", json={"restaurant_id": "R01", "pin": "9999"})

    assert response.status_code == 400
    content = log_file.read_text(encoding="utf-8")
    assert "WARNING api.error_handlers: Refused POST /owners/login (400):" in content
    assert "INFO api.request_logging: POST /owners/login -> 400" in content
    assert "9999" not in content


def test_startup_persistence_error_is_logged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail() -> None:
        raise PersistenceError("damaged restaurant file")

    monkeypatch.setattr(dependencies, "DATA_DIR", tmp_path)
    monkeypatch.setattr(dependencies, "get_restaurant_service", fail)

    with pytest.raises(PersistenceError):
        with TestClient(main.app):
            pass

    log_path = tmp_path / "state" / "catalog.log"
    assert "ERROR api: Startup failed: damaged restaurant file" in log_path.read_text(encoding="utf-8")
    assert not any(isinstance(handler, logging.FileHandler) for handler in logging.getLogger("api").handlers)
