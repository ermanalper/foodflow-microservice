from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.error_handlers import add_error_handlers
from api.restaurant_router import router
from dependencies import DATA_DIR, get_restaurant_service
from domain.clock import Clock
from domain.money import Money
from domain.services.impl.restaurant_service_impl import RestaurantServiceImpl
from infrastructure.dal.json_restaurant_repository import JsonRestaurantRepository


class FixedClock(Clock):
    def now(self) -> datetime:
        return datetime(2026, 11, 23, 10, 30)  # Monday: R01 opens at 10:00, R02 at 12:00


@pytest.fixture
def state(tmp_path: Path) -> Path:
    return tmp_path / "restaurants.json"


@pytest.fixture
def repository(state: Path) -> JsonRestaurantRepository:
    return JsonRestaurantRepository(DATA_DIR / "restaurants.json", state)


@pytest.fixture
def client(repository: JsonRestaurantRepository) -> TestClient:
    service = RestaurantServiceImpl(repository, FixedClock())
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_restaurant_service] = lambda: service
    add_error_handlers(app)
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


def test_get_restaurant(client: TestClient) -> None:
    response = client.get("/restaurants/R01")

    assert response.status_code == 200
    assert response.json() == client.get("/restaurants").json()[0]


def test_menu_shows_the_saved_price_and_availability(
    client: TestClient, repository: JsonRestaurantRepository
) -> None:  # UC4, BR-17
    restaurant = repository.get("R01")
    assert restaurant is not None
    restaurant.get_menu_item("R01-01").change_price(Money(Decimal("199.99")))
    restaurant.get_menu_item("R01-01").set_available(False)
    repository.save(restaurant)

    response = client.get("/restaurants/R01/menu")

    assert response.status_code == 200
    menu = response.json()
    assert len(menu) == 7
    assert menu[0] == {
        "id": "R01-01",
        "name": "Lahmacun",
        "category": "Main",
        "price": "199.99",
        "available": False,
    }
    assert menu[1]["available"] is True


@pytest.mark.parametrize("path", ["/restaurants/R99", "/restaurants/R99/menu", "/restaurants/R99/open"])
def test_unknown_restaurant_is_404(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 404
    assert response.json() == {"detail": "There is no restaurant R99."}


def test_open_at_a_given_time_or_now(client: TestClient) -> None:  # BR-10
    assert client.get("/restaurants/R01/open").json() == {"is_open": True}
    assert client.get("/restaurants/R01/open", params={"at": "2026-11-23T09:00:00"}).json() == {"is_open": False}


def test_open_refuses_a_wrong_time(client: TestClient) -> None:
    assert client.get("/restaurants/R01/open", params={"at": "noon"}).status_code == 400


def test_storage_error_does_not_show_the_file_path(client: TestClient, state: Path) -> None:
    state.write_text("{", encoding="utf-8")

    response = client.get("/restaurants")

    assert response.status_code == 500
    assert response.json() == {"detail": "The data could not be read or saved."}



def test_owner_login_succeeds_and_refuses_wrong_credentials(client: TestClient) -> None:  # CO7
    ok = client.post("/owners/login", json={"restaurant_id": "R01", "pin": "1111"})
    assert ok.status_code == 200
    assert ok.json() == {"restaurant_id": "R01"}

    wrong_pin = client.post("/owners/login", json={"restaurant_id": "R01", "pin": "0000"})
    assert wrong_pin.status_code == 400

    unknown = client.post("/owners/login", json={"restaurant_id": "R99", "pin": "1111"})
    assert unknown.status_code == 400



def test_add_menu_item_returns_201_and_appears_on_menu(client: TestClient) -> None:  # CO8, BR-18
    response = client.post(
        "/restaurants/R01/menu",
        json={"name": "Baklava", "category": "Dessert", "price": "210.00"},
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": "R01-08",
        "name": "Baklava",
        "category": "Dessert",
        "price": "210.00",
        "available": True,
    }
    menu_ids = [item["id"] for item in client.get("/restaurants/R01/menu").json()]
    assert "R01-08" in menu_ids



def test_add_menu_item_refuses_bad_price_and_unknown_restaurant(client: TestClient) -> None:  # BR-1
    bad_price = client.post(
        "/restaurants/R01/menu",
        json={"name": "Free", "category": "Main", "price": "0"},
    )
    assert bad_price.status_code == 400

    unknown = client.post(
        "/restaurants/R99/menu",
        json={"name": "Baklava", "category": "Dessert", "price": "210.00"},
    )
    assert unknown.status_code == 404



def test_patch_menu_item_updates_price_and_availability(client: TestClient) -> None:  # CO9, CO10, BR-17
    price_res = client.patch("/restaurants/R01/menu/R01-01", json={"price": "165.50"})
    assert price_res.status_code == 200
    assert price_res.json()["price"] == "165.50"
    assert price_res.json()["available"] is True

    avail_res = client.patch("/restaurants/R01/menu/R01-01", json={"available": False})
    assert avail_res.status_code == 200
    assert avail_res.json()["price"] == "165.50"
    assert avail_res.json()["available"] is False



def test_patch_menu_item_refuses_bad_price_and_unknown_item(client: TestClient) -> None:  # BR-1
    assert client.patch("/restaurants/R01/menu/R01-01", json={"price": "-10"}).status_code == 400
    assert client.patch("/restaurants/R01/menu/R01-99", json={"available": False}).status_code == 404
    assert client.patch("/restaurants/R99/menu/R01-01", json={"available": False}).status_code == 404