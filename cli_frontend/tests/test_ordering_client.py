import json
from collections.abc import Callable

import httpx
import pytest

from clients.ordering_client import OrderingClient
from errors import ServiceError

CUSTOMER = {"email": "ayse@example.com", "name": "Ayşe", "surname": "Yılmaz", "district": "Kadıköy", "street": "Moda 1"}


def client_with(answer: Callable[[httpx.Request], httpx.Response]) -> OrderingClient:
    client = OrderingClient("http://ordering", 1.0)
    client._http = httpx.Client(base_url="http://ordering", transport=httpx.MockTransport(answer))
    return client


def test_register_posts_the_customer() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.path) == ("POST", "/customers")
        return httpx.Response(201, json=json.loads(request.content))

    assert client_with(answer).register(CUSTOMER) == CUSTOMER


def test_email_is_escaped_in_the_path() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.raw_path == b"/customers/a%3Fb%2Fc%40example.com"
        return httpx.Response(200, json=CUSTOMER)

    assert client_with(answer).get_customer("a?b/c@example.com") == CUSTOMER


def test_refusal_becomes_a_service_error_with_its_message() -> None:
    with pytest.raises(ServiceError) as error:
        client_with(lambda request: httpx.Response(404, json={"detail": "not found"})).get_customer("a@b")
    assert error.value.message == "not found"


@pytest.mark.parametrize("response", [httpx.Response(500, text="oops"), httpx.Response(200, text="<html>"), httpx.Response(500, json=[])])
def test_unexpected_answer_becomes_a_service_error(response: httpx.Response) -> None:
    with pytest.raises(ServiceError, match="unexpected answer"):
        client_with(lambda request: response).get_customer("a@b")


@pytest.mark.parametrize("failure", [httpx.ConnectError("refused"), httpx.ReadTimeout("slow")])
def test_stopped_service_becomes_a_service_error(failure: httpx.RequestError) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        raise failure

    with pytest.raises(ServiceError, match="not available"):
        client_with(answer).get_customer("a@b")


def test_add_to_cart_posts_the_item() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.path) == ("POST", "/customers/ayse@example.com/cart/items")
        assert json.loads(request.content) == {"restaurant_id": "R01", "item_id": "R01-01", "quantity": 2}
        return httpx.Response(200, json={"lines": []})

    assert client_with(answer).add_to_cart("ayse@example.com", "R01", "R01-01", 2) == {"lines": []}


def test_get_cart() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.path) == ("GET", "/customers/ayse@example.com/cart")
        return httpx.Response(200, json={"lines": []})

    assert client_with(answer).get_cart("ayse@example.com") == {"lines": []}


def test_place_order() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.raw_path) == ("POST", b"/customers/a%40b/orders")
        return httpx.Response(201, json={"order_number": 1001})

    assert client_with(answer).place_order("a@b") == {"order_number": 1001}


def test_change_remove_and_clear_requests() -> None:
    requests: list[tuple[str, bytes, bytes]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        requests.append((request.method, request.url.raw_path, request.content))
        return httpx.Response(200, json={"lines": []})

    client = client_with(answer)
    client.change_quantity("a@b", "R01/01", 5)
    client.remove_from_cart("a@b", "R01/01")
    client.clear_cart("a@b")

    assert requests == [
        ("PATCH", b"/customers/a%40b/cart/items/R01%2F01", b'{"quantity":5}'),
        ("DELETE", b"/customers/a%40b/cart/items/R01%2F01", b""),
        ("DELETE", b"/customers/a%40b/cart", b""),
    ]

def test_list_customer_orders() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.raw_path == b"/customers/a%40b/orders"

        return httpx.Response(200, json=[{"order_number": 1001}])

    assert client_with(answer).list_customer_orders("a@b") == [
        {"order_number": 1001}
    ]

@pytest.mark.parametrize("action, args, body", [
    (
            "accept",
            ("R01", 1001, 25),
            {"restaurant_id": "R01", "prep_minutes": 25}
    ),
    (
            "reject",
            ("R01", 1001, "Out of stock"),
            {"restaurant_id": "R01", "reason": "Out of stock"}
    ),
    (
            "mark_ready",
            ("R01", 1001),
            {"restaurant_id": "R01"}
    ),
    (
            "cancel",
            ("ayse@example.com", 1001),
            {"email": "ayse@example.com"}
    )
])
def test_order_action_requests(action, args, body):
    def answer(request):
        endpoint = "ready" if action == "mark_ready" else action

        assert request.method == "POST"
        assert request.url.path == f"/orders/1001/{endpoint}"
        assert json.loads(request.content) == body

        return httpx.Response(200, json={"order_number": 1001})

    client = client_with(answer)
    result = getattr(client, action)(*args)

    assert result["order_number"] == 1001


@pytest.mark.parametrize("status", [None, "PLACED"])
def test_list_restaurant_orders(status):
    def answer(request):
        assert request.method == "GET"
        assert request.url.path == "/restaurants/R01/orders"
        assert request.url.params.get("status") == status

        return httpx.Response(200, json=[{"order_number": 1001}])

    result = client_with(answer).list_restaurant_orders("R01", status)

    assert result == [{"order_number": 1001}]