import json
from collections.abc import Callable

import httpx
import pytest

from domain.errors import OrderStatusError, ServiceUnavailableError
from infrastructure.clients.http_ordering_client import HttpOrderingClient


def client_with(answer: Callable[[httpx.Request], httpx.Response]) -> HttpOrderingClient:
    client = HttpOrderingClient("http://ordering", 1.0)
    client._http = httpx.Client(base_url="http://ordering", transport=httpx.MockTransport(answer))
    return client


def test_assign_courier_sends_the_courier() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert (request.method, request.url.path) == ("POST", "/orders/1001/courier")
        assert json.loads(request.content) == {"courier_id": "C01", "courier_name": "Ahmet Şimşek"}
        return httpx.Response(200, json={"order_number": 1001})

    client_with(answer).assign_courier(1001, "C01", "Ahmet Şimşek")


def test_status_changes_have_their_own_path() -> None:
    paths: list[tuple[str, str]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        paths.append((request.method, request.url.path))
        return httpx.Response(200, json={"order_number": 1001})

    client = client_with(answer)
    client.mark_picked_up(1001)
    client.mark_delivered(1001)

    assert paths == [("POST", "/orders/1001/picked-up"), ("POST", "/orders/1001/delivered")]


@pytest.mark.parametrize("status", [404, 409])
def test_refusal_keeps_the_message_of_ordering(status: int) -> None:
    client = client_with(lambda request: httpx.Response(status, json={"detail": "Not now."}))

    with pytest.raises(OrderStatusError, match="Not now."):
        client.assign_courier(1001, "C01", "Ahmet Şimşek")


@pytest.mark.parametrize("response", [httpx.Response(500), httpx.Response(404, text="other server")])
def test_unusable_answer(response: httpx.Response) -> None:
    with pytest.raises(ServiceUnavailableError):
        client_with(lambda request: response).assign_courier(1001, "C01", "Ahmet Şimşek")


@pytest.mark.parametrize("failure", [httpx.ConnectError("refused"), httpx.ReadTimeout("slow")])
def test_no_answer(failure: httpx.RequestError) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        raise failure

    with pytest.raises(ServiceUnavailableError):
        client_with(answer).assign_courier(1001, "C01", "Ahmet Şimşek")

def test_get_order_status():
    def answer(request):
        assert request.method == "GET"
        assert request.url.path == "/orders/1001"

        return httpx.Response(
            200, json={"status": "READY"}
        )

    assert client_with(answer).get_order_status(1001) == "READY"


@pytest.mark.parametrize("response", [
    httpx.Response(503),
    httpx.Response(404),
    httpx.Response(200, json={}),
    httpx.Response(200, json={"status": 123}),
])
def test_get_order_status_invalid_response(response):
    client = client_with(lambda request: response)

    with pytest.raises(ServiceUnavailableError):
        client.get_order_status(1001)


def test_get_order_status_connection_failure():
    def answer(request):
        raise httpx.ConnectError("refused")

    with pytest.raises(ServiceUnavailableError):
        client_with(answer).get_order_status(1001)