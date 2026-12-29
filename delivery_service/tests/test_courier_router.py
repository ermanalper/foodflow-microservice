"""The courier endpoints with the real service and JSON files in a temporary folder."""

import json
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dependencies import get_courier_service
from domain.clients.ordering_client import OrderingClient
from domain.courier import Courier
from domain.courier_dispatcher import CourierDispatcher
from domain.delivery_job import DeliveryJob
from domain.district_map import DistrictMap
from domain.errors import ServiceUnavailableError
from domain.repositories.courier_repository import CourierRepository
from domain.services.impl.courier_service_impl import CourierServiceImpl
from infrastructure.dal.json_courier_repository import JsonCourierRepository
from infrastructure.dal.json_job_queue_repository import JsonJobQueueRepository
from infrastructure.system_clock import SystemClock
from main import app

JOB = DeliveryJob(1001, "Kebapçı Mehmet", "Kadıköy", "Üsküdar", "Çarşı Cad. 5", datetime(2026, 11, 20, 21, 30))
OFFLINE = {"courier_id": "C01", "online": False, "district": "Kadıköy", "active_order_number": None}
ASSIGNMENT = {
    "order_number": 1001,
    "restaurant_name": "Kebapçı Mehmet",
    "restaurant_district": "Kadıköy",
    "delivery_district": "Üsküdar",
    "delivery_street": "Çarşı Cad. 5",
}


class FakeOrderingClient(OrderingClient):
    def mark_picked_up(self, order_number: int) -> None:
        pass

    def mark_delivered(self, order_number: int) -> None:
        raise ServiceUnavailableError("no answer")

    def assign_courier(self, order_number: int, courier_id: str, courier_name: str) -> None:
        pass

    def get_order_status(self, order_number: int) -> str:
        return "ACCEPTED"


@pytest.fixture
def couriers(tmp_path: Path) -> CourierRepository:
    seed = tmp_path / "couriers.json"
    row = {"id": "C01", "name": "Ahmet Şimşek", "district": "Kadıköy", "pin": "1111"}
    seed.write_text(json.dumps({"couriers": [row]}), encoding="utf-8")
    return JsonCourierRepository(seed, tmp_path / "state" / "couriers.json")


# Without "with", TestClient does not run the lifespan, so the real data folder is not touched
@pytest.fixture
def client(couriers: CourierRepository, tmp_path: Path) -> Iterator[TestClient]:
    service = CourierServiceImpl(
        couriers,
        JsonJobQueueRepository(tmp_path / "state" / "job_queue.json"),
        CourierDispatcher(DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): 5.2}, same_district_km=2.0)),
        FakeOrderingClient(),
        SystemClock(None),
    )
    app.dependency_overrides[get_courier_service] = lambda: service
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


def test_assignment_answers_with_the_courier(client: TestClient) -> None:
    client.post("/couriers/C01/online")

    answer = client.post("/assignments", json=ASSIGNMENT)

    assert (answer.status_code, answer.json()) == (200, {"courier_id": "C01", "courier_name": "Ahmet Şimşek"})


def test_waiting_order_is_given_to_the_courier_who_goes_online(client: TestClient) -> None:  # BR-15
    answer = client.post("/assignments", json=ASSIGNMENT)
    assert (answer.status_code, answer.json()) == (200, {"courier_id": None, "courier_name": None})

    assert client.post("/couriers/C01/online").json()["active_order_number"] == 1001


def test_assignment_for_an_unknown_district_is_a_bad_request(client: TestClient) -> None:
    client.post("/couriers/C01/online")

    assert client.post("/assignments", json={**ASSIGNMENT, "restaurant_district": "Ankara"}).status_code == 400


@pytest.mark.parametrize("action", ["online", "offline"])
def test_unknown_courier_is_not_found(client: TestClient, action: str) -> None:
    answer = client.post(f"/couriers/C99/{action}")

    assert (answer.status_code, answer.json()) == (404, {"detail": "Courier C99 not found."})


def test_storage_error_does_not_show_the_file_path(client: TestClient, tmp_path: Path) -> None:
    (tmp_path / "state" / "couriers.json").write_text("{", encoding="utf-8")

    answer = client.post("/couriers/C01/online")

    assert (answer.status_code, answer.json()) == (500, {"detail": "The data could not be read or saved."})


def test_only_the_assigned_courier_picks_up(client: TestClient) -> None:  # BR-16
    assert client.post("/couriers/C01/pickup/1001").status_code == 409

    client.post("/couriers/C01/online")
    client.post("/assignments", json=ASSIGNMENT)

    answer = client.post("/couriers/C01/pickup/1001")
    assert (answer.status_code, answer.json()["active_order_number"]) == (200, 1001)


def test_deliver_is_unavailable_if_ordering_does_not_answer(client: TestClient) -> None:
    client.post("/couriers/C01/online")
    client.post("/assignments", json=ASSIGNMENT)

    assert client.post("/couriers/C01/deliver/1001").status_code == 503

def test_view_job_without_assignment(client):
    response = client.get("/couriers/C01/job")

    assert response.status_code == 200
    assert response.json() is None


def test_view_current_job(client):
    client.post("/couriers/C01/online")
    client.post("/assignments", json=ASSIGNMENT)

    response = client.get("/couriers/C01/job")

    assert response.status_code == 200
    assert response.json() == {
        "order_number": 1001,
        "order_status": "ACCEPTED",
        "restaurant_name": "Kebapçı Mehmet",
        "delivery_district": "Üsküdar",
        "delivery_street": "Çarşı Cad. 5",
    }


def test_view_job_unknown_courier(client):
    response = client.get("/couriers/C99/job")

    assert response.status_code == 404


def test_view_job_ordering_unavailable(client, monkeypatch):
    def fail(self, order_number):
        raise ServiceUnavailableError("no answer")

    monkeypatch.setattr(
        FakeOrderingClient, "get_order_status", fail
    )

    client.post("/couriers/C01/online")
    client.post("/assignments", json=ASSIGNMENT)

    response = client.get("/couriers/C01/job")

    assert response.status_code == 503