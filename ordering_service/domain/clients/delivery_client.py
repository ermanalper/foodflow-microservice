from typing import Protocol

from domain.order import Order, CourierInfo


class DeliveryClient(Protocol):
    def request_courier(self, order: Order) -> CourierInfo | None:
        ...