import json
from unittest.mock import Mock

import httpx
import pytest

from domain.address import Address
from domain.courier_info import CourierInfo
from domain.errors import ServiceUnavailableError
from domain.order import Order
from infrastructure.clients.http_delivery_client import HttpDeliveryClient


@pytest.fixture
def order():
    order = Mock(spec=Order)
    order.order_number = 1001
    order.restaurant_name = "Kebapci"
    order.restaurant_district = "Kadikoy"
    order.delivery_address = Address("Uskudar", "Moda 1")
    return order


def client_with(answer):
    client = HttpDeliveryClient("http://delivery", 3.0)
    client._http = httpx.Client(
        base_url="http://delivery",
        transport=httpx.MockTransport(answer)
    )
    return client


def test_request_courier(order):
    def answer(request):
        assert request.method == "POST"
        assert request.url.path == "/assignments"

        assert json.loads(request.content) == {
            "order_number": 1001,
            "restaurant_name": "Kebapci",
            "restaurant_district": "Kadikoy",
            "delivery_district": "Uskudar",
            "delivery_street": "Moda 1"
        }

        return httpx.Response(
            200,
            json={
                "courier_id": "C01",
                "courier_name": "Ahmet"
            }
        )

    result = client_with(answer).request_courier(order)

    assert result == CourierInfo("C01", "Ahmet")


def test_no_courier_available(order):
    client = client_with(
        lambda request: httpx.Response(
            200,
            json={"courier_id": None, "courier_name": None}
        )
    )

    assert client.request_courier(order) is None


@pytest.mark.parametrize("failure", [
    httpx.ConnectError("refused"),
    httpx.ReadTimeout("timeout")
])
def test_delivery_unavailable(order, failure):
    def answer(request):
        raise failure

    with pytest.raises(ServiceUnavailableError):
        client_with(answer).request_courier(order)


@pytest.mark.parametrize("response", [
    httpx.Response(500),
    httpx.Response(200, text="Invalid JSON"),
    httpx.Response(200, json={}),
    httpx.Response(200, json={
        "courier_id": "C01",
        "courier_name": None
    })
])
def test_invalid_delivery_response(order, response):
    client = client_with(lambda request: response)

    with pytest.raises(ServiceUnavailableError):
        client.request_courier(order)