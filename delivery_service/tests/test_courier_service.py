"""CourierServiceImpl with a fake of the Ordering service and real JSON files in a temporary folder."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from domain.clients.ordering_client import OrderingClient
from domain.clock import Clock
from domain.courier import Courier
from domain.courier_dispatcher import CourierDispatcher
from domain.district_map import DistrictMap
from domain.errors import DomainError, OrderStatusError, ServiceUnavailableError
from domain.repositories.courier_repository import CourierRepository
from domain.repositories.job_queue_repository import JobQueueRepository
from domain.services.impl.courier_service_impl import CourierServiceImpl
from domain.services.interfaces.courier_service import CourierService
from infrastructure.dal.json_courier_repository import JsonCourierRepository
from infrastructure.dal.json_job_queue_repository import JsonJobQueueRepository

DISTRICTS = DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): 5.2}, same_district_km=2.0)


class FakeOrderingClient(OrderingClient):
    def __init__(self) -> None:
        self.assigned: list[tuple[int, str, str]] = []
        self.errors: dict[int, DomainError] = {}

    def assign_courier(self, order_number: int, courier_id: str, courier_name: str) -> None:
        if order_number in self.errors:
            raise self.errors[order_number]
        self.assigned.append((order_number, courier_id, courier_name))


# One minute later at every call, so the order of the jobs is known
class TickingClock(Clock):
    def __init__(self) -> None:
        self._now = datetime(2026, 11, 20, 21, 30)

    def now(self) -> datetime:
        self._now += timedelta(minutes=1)
        return self._now


@pytest.fixture
def couriers(tmp_path: Path) -> CourierRepository:
    seed = tmp_path / "couriers.json"
    rows = [
        {"id": "C01", "name": "Ahmet Şimşek", "district": "Kadıköy", "pin": "1111"},
        {"id": "C02", "name": "Elif Demir", "district": "Üsküdar", "pin": "2222"},
    ]
    seed.write_text(json.dumps({"couriers": rows}), encoding="utf-8")
    return JsonCourierRepository(seed, tmp_path / "state" / "couriers.json")


@pytest.fixture
def queue(tmp_path: Path) -> JobQueueRepository:
    return JsonJobQueueRepository(tmp_path / "state" / "job_queue.json")


@pytest.fixture
def ordering() -> FakeOrderingClient:
    return FakeOrderingClient()


@pytest.fixture
def service(couriers: CourierRepository, queue: JobQueueRepository, ordering: FakeOrderingClient) -> CourierService:
    return CourierServiceImpl(couriers, queue, CourierDispatcher(DISTRICTS), ordering, TickingClock())


def assign(service: CourierService, order_number: int) -> str | None:
    courier = service.assign(order_number, "Kebapçı Mehmet", "Kadıköy", "Üsküdar", "Çarşı Cad. 5")
    return None if courier is None else courier.id


def job_of(courier: Courier | None) -> int | None:
    assert courier is not None
    return None if courier.active_job is None else courier.active_job.order_number


def waiting(queue: JobQueueRepository) -> list[int]:
    return [job.order_number for job in queue.list_waiting()]


def test_order_goes_to_the_nearest_courier(
    service: CourierService, couriers: CourierRepository, queue: JobQueueRepository, ordering: FakeOrderingClient
) -> None:  # BR-15
    service.go_online("C02")
    service.go_online("C01")

    assert assign(service, 1001) == "C01"
    assert job_of(couriers.get("C01")) == 1001
    assert job_of(couriers.get("C02")) is None
    assert waiting(queue) == []
    assert ordering.assigned == []  # Ordering gets the courier in the answer


def test_same_order_gets_the_same_courier(service: CourierService, couriers: CourierRepository) -> None:
    service.go_online("C01")
    service.go_online("C02")

    assert [assign(service, 1001), assign(service, 1001)] == ["C01", "C01"]
    assert job_of(couriers.get("C02")) is None


def test_same_order_waits_only_once(service: CourierService, queue: JobQueueRepository) -> None:
    assert [assign(service, 1001), assign(service, 1001)] == [None, None]
    assert waiting(queue) == [1001]


def test_two_orders_at_the_same_time_do_not_get_one_courier(service: CourierService, queue: JobQueueRepository) -> None:
    service.go_online("C01")

    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(lambda number: assign(service, number), range(1001, 1009)))

    assert sorted(answers, key=str) == ["C01"] + [None] * 7
    assert len(waiting(queue)) == 7


def test_courier_going_online_gets_the_oldest_waiting_order(
    service: CourierService, queue: JobQueueRepository, ordering: FakeOrderingClient
) -> None:  # BR-15
    assign(service, 1001)
    assign(service, 1002)

    assert job_of(service.go_online("C02")) == 1001
    assert ordering.assigned == [(1001, "C02", "Elif Demir")]
    assert waiting(queue) == [1002]


def test_order_keeps_waiting_if_ordering_does_not_answer(
    service: CourierService, queue: JobQueueRepository, ordering: FakeOrderingClient
) -> None:  # CO16
    assign(service, 1001)
    ordering.errors[1001] = ServiceUnavailableError("no answer")

    courier = service.go_online("C01")

    assert courier.online
    assert job_of(courier) is None
    assert waiting(queue) == [1001]

    ordering.errors.clear()
    assert job_of(service.go_online("C01")) == 1001
    assert waiting(queue) == []


def test_refused_order_does_not_block_the_next_one(
    service: CourierService, queue: JobQueueRepository, ordering: FakeOrderingClient
) -> None:
    assign(service, 1001)
    assign(service, 1002)
    ordering.errors[1001] = OrderStatusError("not accepted")

    assert job_of(service.go_online("C01")) == 1002
    assert waiting(queue) == [1001]
