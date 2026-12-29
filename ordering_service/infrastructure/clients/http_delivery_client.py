import httpx

from domain.order import Order, CourierInfo
from domain.errors import ServiceUnavailableError


# GRASP Pure Fabrication & SOLID DIP: implements DeliveryClient over HTTP with timeouts.
class HttpDeliveryClient:

    def __init__(self, base_url: str, timeout: float) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            timeout=timeout
        )

    def request_courier(self, order: Order) -> CourierInfo | None:

        try:
            response = self._http.post(
                "/assignments",
                json={
                    "order_number": order.order_number,
                    "restaurant_name": order.restaurant_name,
                    "restaurant_district": order.restaurant_district,
                    "delivery_district": order.delivery_address.district,
                    "delivery_street": order.delivery_address.street
                }
            )

            response.raise_for_status()
            data = response.json()

            courier_id = data["courier_id"]
            courier_name = data["courier_name"]

            if courier_id is None and courier_name is None:
                return None

            if not isinstance(courier_id, str) or not isinstance(courier_name, str):
                raise ValueError("Invalid courier response")

            return CourierInfo(
                courier_id=courier_id,
                name=courier_name
            )

        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise ServiceUnavailableError(
                "The delivery service is not available. "
                "The order was not accepted."
            ) from exc