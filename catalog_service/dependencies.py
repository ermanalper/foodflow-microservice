import os
from datetime import datetime
from pathlib import Path

from domain.clock import Clock
from domain.repositories.restaurant_repository import RestaurantRepository
from domain.services.impl.restaurant_service_impl import RestaurantServiceImpl
from domain.services.interfaces.restaurant_service import RestaurantService
from infrastructure.dal.json_restaurant_repository import JsonRestaurantRepository
from infrastructure.system_clock import SystemClock

DATA_DIR = Path(__file__).parent / "data"

# Singleton instances
_clock_instance: Clock | None = None
_restaurant_repository_instance: RestaurantRepository | None = None
_restaurant_service_instance: RestaurantService | None = None


def get_clock() -> Clock:
    global _clock_instance
    if _clock_instance is None:
        start_at = os.environ.get("FOODFLOW_TIME")
        _clock_instance = SystemClock(datetime.fromisoformat(start_at) if start_at else None)
    return _clock_instance


def get_restaurant_repository() -> RestaurantRepository:
    global _restaurant_repository_instance
    if _restaurant_repository_instance is None:
        _restaurant_repository_instance = JsonRestaurantRepository(
            seed_path=DATA_DIR / "restaurants.json",
            state_path=DATA_DIR / "state" / "restaurants.json",
        )
    return _restaurant_repository_instance


def get_restaurant_service() -> RestaurantService:
    global _restaurant_service_instance
    if _restaurant_service_instance is None:
        _restaurant_service_instance = RestaurantServiceImpl(
            restaurants=get_restaurant_repository(),
            clock=get_clock(),
        )
    return _restaurant_service_instance
