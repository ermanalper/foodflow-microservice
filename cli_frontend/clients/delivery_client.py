from typing import Any
from urllib.parse import quote

from clients.service_client import ServiceClient


class DeliveryClient(ServiceClient):
    def __init__(self, base_url: str, timeout: float) -> None:
        super().__init__("delivery", base_url, timeout)

    def login(self, courier_id: str, pin: str) -> str:
        answer = self._request("POST", "/couriers/login", body={"courier_id": courier_id, "pin": pin})
        return str(answer["courier_id"])

    def go_online(self, courier_id: str) -> dict[str, Any]:
        return self._request("POST", f"/couriers/{quote(courier_id, safe='')}/online")

    def go_offline(self, courier_id: str) -> dict[str, Any]:
        return self._request("POST", f"/couriers/{quote(courier_id, safe='')}/offline")

    def pick_up(self, courier_id: str, order_number: int) -> dict[str, Any]:
        return self._request("POST", f"/couriers/{quote(courier_id, safe='')}/pickup/{order_number}")

    def deliver(self, courier_id: str, order_number: int) -> dict[str, Any]:
        return self._request("POST", f"/couriers/{quote(courier_id, safe='')}/deliver/{order_number}")

    def get_job(self, courier_id: str) -> dict[str, Any] | None:
        return self._request(
            "GET", f"/couriers/{quote(courier_id, safe='')}/job"
        )