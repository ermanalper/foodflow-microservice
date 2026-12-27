from datetime import datetime
from pathlib import Path

import pytest

from dependencies import DATA_DIR
from domain.clock import Clock
from domain.errors import RestaurantNotFoundError
from domain.services.impl.restaurant_service_impl import RestaurantServiceImpl
from infrastructure.dal.json_restaurant_repository import JsonRestaurantRepository


class FixedClock(Clock):
    def now(self) -> datetime:
        return datetime(2026, 11, 23, 10, 30)


@pytest.fixture
def service(tmp_path: Path) -> RestaurantServiceImpl:
    repository = JsonRestaurantRepository(DATA_DIR / "restaurants.json", tmp_path / "restaurants.json")
    return RestaurantServiceImpl(repository, FixedClock())


def test_is_open_uses_the_given_time_or_the_clock(service: RestaurantServiceImpl) -> None:  # BR-10
    assert service.is_open("R01", None)
    assert not service.is_open("R01", datetime(2026, 11, 23, 9, 0))


def test_is_open_refuses_an_unknown_restaurant(service: RestaurantServiceImpl) -> None:
    with pytest.raises(RestaurantNotFoundError):
        service.is_open("R99", None)
