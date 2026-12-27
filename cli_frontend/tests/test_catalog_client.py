import json

import httpx
import pytest

from clients.catalog_client import CatalogClient
from errors import ServiceError


def test_filters_go_into_the_query_and_a_missing_one_is_empty() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.path) == ("GET", "/restaurants")
        assert dict(request.url.params) == {"cuisine": "", "district": "Kadıköy"}
        return httpx.Response(200, json=[{"id": "R01"}])

    client = CatalogClient("http://catalog", 1.0)
    client._http = httpx.Client(base_url="http://catalog", transport=httpx.MockTransport(answer))

    assert client.list_restaurants(None, "Kadıköy") == [{"id": "R01"}]


def test_restaurant_id_is_escaped_in_the_menu_path() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.raw_path) == ("GET", b"/restaurants/R%2F01%3F/menu")
        return httpx.Response(200, json=[])

    client = CatalogClient("http://catalog", 1.0)
    client._http = httpx.Client(base_url="http://catalog", transport=httpx.MockTransport(answer))

    assert client.get_menu("R/01?") == []


def test_stopped_catalog_is_named_in_the_message() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    client = CatalogClient("http://catalog", 1.0)
    client._http = httpx.Client(base_url="http://catalog", transport=httpx.MockTransport(answer))

    with pytest.raises(ServiceError, match="catalog service is not available"):
        client.list_restaurants(None, None)


def test_login_owner_posts_credentials() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.path) == ("POST", "/owners/login")
        assert json.loads(request.content) == {"restaurant_id": "R01", "pin": "1111"}
        return httpx.Response(200, json={"restaurant_id": "R01"})

    client = CatalogClient("http://catalog", 1.0)
    client._http = httpx.Client(base_url="http://catalog", transport=httpx.MockTransport(answer))

    assert client.login_owner("R01", "1111") == "R01"


def test_add_menu_item_escapes_restaurant_id_and_posts_body() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.raw_path) == ("POST", b"/restaurants/R%2F01/menu")
        assert json.loads(request.content) == {"name": "Baklava", "category": "Dessert", "price": "210.00"}
        return httpx.Response(
            201,
            json={"id": "R01-08", "name": "Baklava", "category": "Dessert", "price": "210.00", "available": True},
        )

    client = CatalogClient("http://catalog", 1.0)
    client._http = httpx.Client(base_url="http://catalog", transport=httpx.MockTransport(answer))

    assert client.add_menu_item("R/01", "Baklava", "Dessert", "210.00")["id"] == "R01-08"


def test_update_menu_item_escapes_ids_and_patches_changes() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.raw_path) == ("PATCH", b"/restaurants/R%2F01/menu/R01%3F01")
        assert json.loads(request.content) == {"available": False}
        return httpx.Response(200, json={"id": "R01-01", "available": False})

    client = CatalogClient("http://catalog", 1.0)
    client._http = httpx.Client(base_url="http://catalog", transport=httpx.MockTransport(answer))

    assert client.update_menu_item("R/01", "R01?01", {"available": False})["available"] is False
