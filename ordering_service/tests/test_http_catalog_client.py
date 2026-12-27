from collections.abc import Callable
from datetime import datetime
from decimal import Decimal

import httpx
import pytest

from domain.errors import RestaurantNotFoundError, ServiceUnavailableError
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.restaurant_info import RestaurantInfo
from infrastructure.clients.http_catalog_client import HttpCatalogClient

AT = datetime(2026, 11, 23, 15, 0)


def client_with(answer: Callable[[httpx.Request], httpx.Response]) -> HttpCatalogClient:
    client = HttpCatalogClient("http://catalog", 1.0)
    client._http = httpx.Client(base_url="http://catalog", transport=httpx.MockTransport(answer))
    return client


def test_get_restaurant_asks_if_it_is_open_at_the_given_time() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/restaurants/R01/open":
            assert request.url.params["at"] == "2026-11-23T15:00:00"
            return httpx.Response(200, json={"is_open": False})
        assert request.url.path == "/restaurants/R01"
        body = {"id": "R01", "name": "Usta", "cuisine": "Turkish", "district": "Kadıköy", "min_basket": "150.0"}
        return httpx.Response(200, json=body | {"is_open": True})

    restaurant = client_with(answer).get_restaurant("R01", AT)

    assert restaurant == RestaurantInfo("R01", "Usta", "Kadıköy", Money(Decimal("150.0")), False)


def test_get_menu() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/restaurants/R01/menu"
        item = {"id": "R01-01", "name": "Lahmacun", "category": "Main", "price": "140.10", "available": True}
        return httpx.Response(200, json=[item])

    menu = client_with(answer).get_menu("R01")

    assert menu == {"R01-01": MenuItemInfo("R01-01", "Lahmacun", Money(Decimal("140.10")), True)}


def test_unknown_restaurant() -> None:
    client = client_with(lambda request: httpx.Response(404, json={"detail": "no"}))
    with pytest.raises(RestaurantNotFoundError):
        client.get_menu("R99")


@pytest.mark.parametrize("response", [httpx.Response(500, json={"detail": "x"}), httpx.Response(200, text="<html>")])
def test_unusable_answer(response: httpx.Response) -> None:
    with pytest.raises(ServiceUnavailableError):
        client_with(lambda request: response).get_menu("R01")


@pytest.mark.parametrize("failure", [httpx.ConnectError("refused"), httpx.ReadTimeout("slow")])
def test_no_answer(failure: httpx.RequestError) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        raise failure

    with pytest.raises(ServiceUnavailableError):
        client_with(answer).get_restaurant("R01", AT)
