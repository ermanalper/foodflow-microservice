"""The courier endpoints with the real service and JSON files in a temporary folder."""

import json
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dependencies import get_courier_service
from domain.courier import Courier
from domain.delivery_job import DeliveryJob
from domain.repositories.courier_repository import CourierRepository
from domain.services.impl.courier_service_impl import CourierServiceImpl
from infrastructure.dal.json_courier_repository import JsonCourierRepository
from main import app

JOB = DeliveryJob(1001, "Kebapçı Mehmet", "Kadıköy", "Üsküdar", "Çarşı Cad. 5", datetime(2026, 11, 20, 21, 30))
OFFLINE = {"courier_id": "C01", "online": False, "district": "Kadıköy", "active_order_number": None}


@pytest.fixture
def couriers(tmp_path: Path) -> CourierRepository:
    seed = tmp_path / "couriers.json"
    row = {"id": "C01", "name": "Ahmet Şimşek", "district": "Kadıköy", "pin": "1111"}
    seed.write_text(json.dumps({"couriers": [row]}), encoding="utf-8")
    return JsonCourierRepository(seed, tmp_path / "state" / "couriers.json")


# Without "with", TestClient does not run the lifespan, so the real data folder is not touched
@pytest.fixture
def client(couriers: CourierRepository) -> Iterator[TestClient]:
    app.dependency_overrides[get_courier_service] = lambda: CourierServiceImpl(couriers)
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def test_courier_logs_in_with_id_and_pin(client: TestClient) -> None:  # UC11
    answer = client.post("/couriers/login", json={"courier_id": "C01", "pin": "1111"})

    assert (answer.status_code, answer.json()) == (200, OFFLINE)


@pytest.mark.parametrize(("courier_id", "pin"), [("C01", "2222"), ("C99", "1111")])
def test_wrong_id_and_wrong_pin_get_the_same_answer(client: TestClient, courier_id: str, pin: str) -> None:
    answer = client.post("/couriers/login", json={"courier_id": courier_id, "pin": pin})

    assert (answer.status_code, answer.json()) == (400, {"detail": "Wrong courier id or PIN."})


def test_login_without_a_pin_is_a_bad_request(client: TestClient) -> None:
    answer = client.post("/couriers/login", json={"courier_id": "C01"})

    assert answer.status_code == 400
    assert "pin" in answer.json()["detail"]


def test_courier_goes_online_and_offline(client: TestClient, couriers: CourierRepository) -> None:  # UC11
    answer = client.post("/couriers/C01/online")
    assert (answer.status_code, answer.json()) == (200, {**OFFLINE, "online": True})
    assert [courier.online for courier in couriers.get_all()] == [True]

    answer = client.post("/couriers/C01/offline")
    assert (answer.status_code, answer.json()) == (200, OFFLINE)
    assert [courier.online for courier in couriers.get_all()] == [False]


def test_courier_with_a_job_stays_online(client: TestClient, couriers: CourierRepository) -> None:  # BR-16
    couriers.save(Courier("C01", "Ahmet Şimşek", "1111", "Kadıköy", online=True, active_job=JOB))

    answer = client.post("/couriers/C01/offline")

    assert answer.status_code == 409
    assert "1001" in answer.json()["detail"]
    assert client.post("/couriers/C01/online").json() == {**OFFLINE, "online": True, "active_order_number": 1001}


@pytest.mark.parametrize("action", ["online", "offline"])
def test_unknown_courier_is_not_found(client: TestClient, action: str) -> None:
    answer = client.post(f"/couriers/C99/{action}")

    assert (answer.status_code, answer.json()) == (404, {"detail": "Courier C99 not found."})


def test_storage_error_does_not_show_the_file_path(client: TestClient, tmp_path: Path) -> None:
    (tmp_path / "state" / "couriers.json").write_text("{", encoding="utf-8")

    answer = client.post("/couriers/C01/online")

    assert (answer.status_code, answer.json()) == (500, {"detail": "The data could not be read or saved."})
