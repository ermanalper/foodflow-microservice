from pathlib import Path

from domain.repositories.courier_repository import CourierRepository
from domain.services.impl.courier_service_impl import CourierServiceImpl
from domain.services.interfaces.courier_service import CourierService
from infrastructure.dal.json_courier_repository import JsonCourierRepository

DATA_DIR = Path(__file__).parent / "data"

# Singleton instances
_courier_repository_instance: CourierRepository | None = None
_courier_service_instance: CourierService | None = None


def get_courier_repository() -> CourierRepository:
    global _courier_repository_instance
    if _courier_repository_instance is None:
        _courier_repository_instance = JsonCourierRepository(
            seed_path=DATA_DIR / "couriers.json",
            state_path=DATA_DIR / "state" / "couriers.json",
        )
    return _courier_repository_instance


def get_courier_service() -> CourierService:
    global _courier_service_instance
    if _courier_service_instance is None:
        _courier_service_instance = CourierServiceImpl(couriers=get_courier_repository())
    return _courier_service_instance
