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

    def change_quantity(self, email: str, item_id: str, quantity: int) -> dict[str, Any]:
        return self._request("PATCH", self._item_path(email, item_id), {"quantity": quantity})

    def remove_from_cart(self, email: str, item_id: str) -> dict[str, Any]:
        return self._request("DELETE", self._item_path(email, item_id))

    def clear_cart(self, email: str) -> dict[str, Any]:
        return self._request("DELETE", f"/customers/{quote(email, safe='')}/cart")

    def place_order(self, email: str) -> dict[str, Any]:
        return self._request("POST", f"/customers/{quote(email, safe='')}/orders")

    def _item_path(self, email: str, item_id: str) -> str:
        return f"/customers/{quote(email, safe='')}/cart/items/{quote(item_id, safe='')}"

    def list_customer_orders(self, email: str) -> list[dict[str, Any]]:
        return self._request("GET", f"/customers/{quote(email, safe='')}/orders")