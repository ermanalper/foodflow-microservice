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
