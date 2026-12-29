import httpx

from domain.clients.ordering_client import OrderingClient
from domain.errors import OrderStatusError, ServiceUnavailableError


# GRASP Pure Fabrication & SOLID DIP: implements OrderingClient over HTTP with timeouts.
class HttpOrderingClient(OrderingClient):
    def __init__(self, base_url: str, timeout: float) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def get_order_status(self, order_number: int) -> str:
        try:
            response = self._http.get(f"/orders/{order_number}")
            response.raise_for_status()

            status = response.json()["status"]

            if not isinstance(status, str) or not status:
                raise ValueError("Invalid order status")

            return status

        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise ServiceUnavailableError(
                "The ordering service is not available now. Please try again later."
            ) from error

    def mark_picked_up(self, order_number: int) -> None:
        self._post(f"/orders/{order_number}/picked-up")

    def mark_delivered(self, order_number: int) -> None:
        self._post(f"/orders/{order_number}/delivered")

    def assign_courier(self, order_number: int, courier_id: str, courier_name: str) -> None:
        self._post(f"/orders/{order_number}/courier", {"courier_id": courier_id, "courier_name": courier_name})

    def _post(self, path: str, body: dict[str, str] | None = None) -> None:
        try:
            response = self._http.post(path, json=body)
            if response.status_code in (404, 409):  # Ordering answered, but it refuses the change
                raise OrderStatusError(str(response.json()["detail"]))
            response.raise_for_status()
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:  # no answer, or not an answer of our API
            raise ServiceUnavailableError(
                "The ordering service is not available now. Please try again later."
            ) from error
