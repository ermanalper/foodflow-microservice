import os
from datetime import datetime
from pathlib import Path

from domain.clients.ordering_client import OrderingClient
from domain.clock import Clock
from domain.courier_dispatcher import CourierDispatcher
from domain.repositories.courier_repository import CourierRepository
from domain.repositories.district_repository import DistrictRepository
from domain.repositories.job_queue_repository import JobQueueRepository
from domain.services.impl.courier_service_impl import CourierServiceImpl
from domain.services.interfaces.courier_service import CourierService
from infrastructure.clients.http_ordering_client import HttpOrderingClient
from infrastructure.dal.json_courier_repository import JsonCourierRepository
from infrastructure.dal.json_district_repository import JsonDistrictRepository
from infrastructure.dal.json_job_queue_repository import JsonJobQueueRepository
from infrastructure.system_clock import SystemClock

DATA_DIR = Path(__file__).parent / "data"
# Less than the 3 seconds that Ordering waits for an assignment, which may have to wait for this call
ORDERING_TIMEOUT_SECONDS = 1.5

# Singleton instances
_courier_repository_instance: CourierRepository | None = None
_job_queue_repository_instance: JobQueueRepository | None = None
_district_repository_instance: DistrictRepository | None = None
_courier_dispatcher_instance: CourierDispatcher | None = None
_ordering_client_instance: OrderingClient | None = None
_clock_instance: Clock | None = None
_courier_service_instance: CourierService | None = None


def get_courier_repository() -> CourierRepository:
    global _courier_repository_instance
    if _courier_repository_instance is None:
        _courier_repository_instance = JsonCourierRepository(
            seed_path=DATA_DIR / "couriers.json",
            state_path=DATA_DIR / "state" / "couriers.json",
        )
    return _courier_repository_instance


def get_job_queue_repository() -> JobQueueRepository:
    global _job_queue_repository_instance
    if _job_queue_repository_instance is None:
        _job_queue_repository_instance = JsonJobQueueRepository(DATA_DIR / "state" / "job_queue.json")
    return _job_queue_repository_instance


def get_district_repository() -> DistrictRepository:
    global _district_repository_instance
    if _district_repository_instance is None:
        _district_repository_instance = JsonDistrictRepository(DATA_DIR / "districts.json")
    return _district_repository_instance


def get_courier_dispatcher() -> CourierDispatcher:
    global _courier_dispatcher_instance
    if _courier_dispatcher_instance is None:
        _courier_dispatcher_instance = CourierDispatcher(get_district_repository().load())
    return _courier_dispatcher_instance


def get_ordering_client() -> OrderingClient:
    global _ordering_client_instance
    if _ordering_client_instance is None:
        url = os.environ.get("ORDERING_URL", "http://127.0.0.1:8002")
        _ordering_client_instance = HttpOrderingClient(url, ORDERING_TIMEOUT_SECONDS)
    return _ordering_client_instance


def get_clock() -> Clock:
    global _clock_instance
    if _clock_instance is None:
        start_at = os.environ.get("FOODFLOW_TIME")
        _clock_instance = SystemClock(datetime.fromisoformat(start_at) if start_at else None)
    return _clock_instance


def get_courier_service() -> CourierService:
    global _courier_service_instance
    if _courier_service_instance is None:
        _courier_service_instance = CourierServiceImpl(
            couriers=get_courier_repository(),
            queue=get_job_queue_repository(),
            dispatcher=get_courier_dispatcher(),
            ordering=get_ordering_client(),
            clock=get_clock(),
        )
    return _courier_service_instance
