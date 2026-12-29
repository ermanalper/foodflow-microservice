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
from domain.errors import DomainError, NotAssignedCourierError, OrderStatusError, ServiceUnavailableError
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
        self.statuses: list[tuple[int, str]] = []

    def mark_picked_up(self, order_number: int) -> None:
        if order_number in self.errors:
            raise self.errors[order_number]
        self.statuses.append((order_number, "PICKED_UP"))

    def mark_delivered(self, order_number: int) -> None:
        if order_number in self.errors:
            raise self.errors[order_number]
        self.statuses.append((order_number, "DELIVERED"))

    def assign_courier(self, order_number: int, courier_id: str, courier_name: str) -> None:
        if order_number in self.errors:
            raise self.errors[order_number]
        self.assigned.append((order_number, courier_id, courier_name))

    def get_order_status(self, order_number: int) -> str:
        if order_number in self.errors:
            raise self.errors[order_number]

        for number, status in reversed(self.statuses):
            if number == order_number:
                return status

        return "ACCEPTED"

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


def test_courier_picks_up_and_delivers_the_order(
    service: CourierService, couriers: CourierRepository, ordering: FakeOrderingClient
) -> None:  # UC12
    service.go_online("C01")
    assign(service, 1001)

    assert job_of(service.pick_up("C01", 1001)) == 1001
    delivered = service.deliver("C01", 1001)

    assert ordering.statuses == [(1001, "PICKED_UP"), (1001, "DELIVERED")]
    assert job_of(delivered) is None
    saved = couriers.get("C01")
    assert saved is not None
    assert (saved.current_district, saved.online, job_of(saved)) == ("Üsküdar", True, None)


def test_another_courier_is_refused_and_ordering_is_not_asked(
    service: CourierService, couriers: CourierRepository, ordering: FakeOrderingClient
) -> None:  # BR-16
    service.go_online("C01")
    service.go_online("C02")
    assign(service, 1001)

    for action in (service.pick_up, service.deliver):
        with pytest.raises(NotAssignedCourierError):
            action("C02", 1001)
    assert ordering.statuses == []
    assert job_of(couriers.get("C01")) == 1001


@pytest.mark.parametrize("error", [OrderStatusError("not picked up"), ServiceUnavailableError("no answer")])
def test_courier_keeps_the_job_if_ordering_refuses_or_does_not_answer(
    service: CourierService, couriers: CourierRepository, ordering: FakeOrderingClient, error: DomainError
) -> None:  # CO19, CO20
    service.go_online("C01")
    assign(service, 1001)
    ordering.errors[1001] = error

    for action in (service.pick_up, service.deliver):
        with pytest.raises(type(error)):
            action("C01", 1001)

    courier = couriers.get("C01")
    assert job_of(courier) == 1001
    assert courier is not None and courier.current_district == "Kadıköy"


def test_after_a_delivery_the_oldest_waiting_order_is_assigned(
    service: CourierService, queue: JobQueueRepository, ordering: FakeOrderingClient
) -> None:  # BR-15
    service.go_online("C01")
    for number in (1001, 1002, 1003):
        assign(service, number)

    assert job_of(service.deliver("C01", 1001)) == 1002
    assert ordering.assigned == [(1002, "C01", "Ahmet Şimşek")]
    assert waiting(queue) == [1003]


def test_delivery_succeeds_even_if_the_next_order_cannot_be_assigned(
    service: CourierService, queue: JobQueueRepository, ordering: FakeOrderingClient
) -> None:  # CO20
    service.go_online("C01")
    assign(service, 1001)
    assign(service, 1002)
    ordering.errors[1002] = ServiceUnavailableError("no answer")

    assert job_of(service.deliver("C01", 1001)) is None
    assert waiting(queue) == [1002]

def test_view_job_without_assignment(service):
    assert service.view_job("C01") is None


def test_view_current_job(service):
    service.go_online("C01")
    assign(service, 1001)

    current = service.view_job("C01")

    assert current is not None
    assert current.job.order_number == 1001
    assert current.job.restaurant_name == "Kebapçı Mehmet"
    assert current.job.delivery_district == "Üsküdar"
    assert current.order_status == "ACCEPTED"

    service.pick_up("C01", 1001)

    assert service.view_job("C01").order_status == "PICKED_UP"


def test_view_job_when_ordering_is_unavailable(service, ordering):
    service.go_online("C01")
    assign(service, 1001)

    ordering.errors[1001] = ServiceUnavailableError("no answer")

    with pytest.raises(ServiceUnavailableError):
        service.view_job("C01")