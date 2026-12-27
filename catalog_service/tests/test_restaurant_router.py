from datetime import datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.restaurant_router import router
from dependencies import DATA_DIR, get_restaurant_service
from domain.clock import Clock
from domain.services.impl.restaurant_service_impl import RestaurantServiceImpl
from infrastructure.dal.json_restaurant_repository import JsonRestaurantRepository


class FixedClock(Clock):
    def now(self) -> datetime:
        return datetime(2026, 11, 23, 10, 30)  # Monday: R01 opens at 10:00, R02 at 12:00


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    repository = JsonRestaurantRepository(DATA_DIR / "restaurants.json", tmp_path / "restaurants.json")
    service = RestaurantServiceImpl(repository, FixedClock())
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_restaurant_service] = lambda: service
    return TestClient(app)


def ids(client: TestClient, **filters: str) -> list[str]:
    response = client.get("/restaurants", params=filters)
    assert response.status_code == 200
    return [restaurant["id"] for restaurant in response.json()]


def test_every_restaurant_is_listed_open_or_closed(client: TestClient) -> None:  # UC2, BR-10
    restaurants = client.get("/restaurants").json()

    assert len(restaurants) == 6
    # the exact body also proves that the owner PIN is not sent
    assert restaurants[0] == {
        "id": "R01",
        "name": "Kebapçı Mehmet",
        "cuisine": "Turkish",
        "district": "Kadıköy",
        "min_basket": "150.0",
        "is_open": True,
    }
    assert restaurants[1]["is_open"] is False


def test_filters(client: TestClient) -> None:  # UC3
    turkish = ids(client, cuisine="turkish")
    kadikoy = ids(client, district="Kadıköy")

    assert len(turkish) == 2
    assert len(kadikoy) == 2
    assert ids(client, cuisine="Turkish", district="Kadıköy") == [i for i in turkish if i in kadikoy]


def test_empty_filter_lists_every_restaurant(client: TestClient) -> None:
    assert len(ids(client, cuisine="", district="")) == 6


def test_no_match_is_an_empty_list(client: TestClient) -> None:
    assert ids(client, cuisine="Klingon") == []
