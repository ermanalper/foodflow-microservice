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

        def list_restaurant_orders(
                self, restaurant_id: str, status: str | None = None
        ) -> list[dict[str, Any]]:
            path = f"/restaurants/{quote(restaurant_id, safe='')}/orders"
        query = {"status": status} if status is not None else None

        return self._request("GET", path, query=query)

    def accept(
            self, restaurant_id: str, order_number: int, prep_minutes: int
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/orders/{order_number}/accept",
            {
                "restaurant_id": restaurant_id,
                "prep_minutes": prep_minutes
            }
        )

    def reject(
            self, restaurant_id: str, order_number: int, reason: str
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/orders/{order_number}/reject",
            {
                "restaurant_id": restaurant_id,
                "reason": reason
            }
        )

    def mark_ready(
            self, restaurant_id: str, order_number: int
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/orders/{order_number}/ready",
            {"restaurant_id": restaurant_id}
        )

    def cancel(
            self, email: str, order_number: int
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/orders/{order_number}/cancel",
            {"email": email}
        )

    def list_restaurant_orders(
            self, restaurant_id: str, status: str | None = None
    ) -> list[dict[str, Any]]:
        path = f"/restaurants/{quote(restaurant_id, safe='')}/orders"
        query = {"status": status} if status is not None else None

        return self._request("GET", path, query=query)