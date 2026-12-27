from typing import Any
from urllib.parse import quote

from clients.service_client import ServiceClient


class OrderingClient(ServiceClient):
    def __init__(self, base_url: str, timeout: float) -> None:
        super().__init__("ordering", base_url, timeout)

    def register(self, customer: dict[str, str]) -> dict[str, Any]:
        return self._request("POST", "/customers", customer)

    def get_customer(self, email: str) -> dict[str, Any]:
        return self._request("GET", f"/customers/{quote(email, safe='')}")

    def get_cart(self, email: str) -> dict[str, Any]:
        return self._request("GET", f"/customers/{quote(email, safe='')}/cart")

    def add_to_cart(self, email: str, restaurant_id: str, item_id: str, quantity: int) -> dict[str, Any]:
        item = {"restaurant_id": restaurant_id, "item_id": item_id, "quantity": quantity}
        return self._request("POST", f"/customers/{quote(email, safe='')}/cart/items", item)
