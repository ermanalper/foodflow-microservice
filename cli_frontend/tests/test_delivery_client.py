import json

import httpx

from clients.delivery_client import DeliveryClient


def client_with(answer: httpx.Response, requests: list[httpx.Request]) -> DeliveryClient:
    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return answer

    client = DeliveryClient("http://delivery", 1.0)
    client._http = httpx.Client(base_url="http://delivery", transport=httpx.MockTransport(handle))
    return client


def test_login_sends_the_id_and_pin_and_gives_the_courier_id() -> None:
    requests: list[httpx.Request] = []
    client = client_with(httpx.Response(200, json={"courier_id": "C01"}), requests)

    assert client.login("C01", "0111") == "C01"
    assert (requests[0].method, requests[0].url.path) == ("POST", "/couriers/login")
    assert json.loads(requests[0].content) == {"courier_id": "C01", "pin": "0111"}


def test_online_and_offline_are_sent_to_the_own_path() -> None:
    requests: list[httpx.Request] = []
    client = client_with(httpx.Response(200, json={"online": True}), requests)

    client.go_online("C01")
    client.go_offline("C/01?")

    assert [(request.method, request.url.raw_path) for request in requests] == [
        ("POST", b"/couriers/C01/online"),
        ("POST", b"/couriers/C%2F01%3F/offline"),
    ]


def test_pick_up_and_deliver_send_the_order_number() -> None:
    requests: list[httpx.Request] = []
    client = client_with(httpx.Response(200, json={"online": True}), requests)

    client.pick_up("C01", 1001)
    client.deliver("C01", 1001)

    assert [(request.method, request.url.path) for request in requests] == [
        ("POST", "/couriers/C01/pickup/1001"),
        ("POST", "/couriers/C01/deliver/1001"),
    ]

def test_get_job():
    requests = []
    job = {"order_number": 1001, "order_status": "READY"}

    client = client_with(
        httpx.Response(200, json=job), requests
    )

    assert client.get_job("C01") == job
    assert requests[0].method == "GET"
    assert requests[0].url.path == "/couriers/C01/job"


def test_get_job_without_assignment():
    requests = []

    client = client_with(
        httpx.Response(
            200,
            content=b"null",
            headers={"Content-Type": "application/json"},
        ),
        requests,
    )

    assert client.get_job("C01") is None