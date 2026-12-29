from abc import abstractmethod
from typing import Protocol

from domain.courier_info import CourierInfo
from domain.order import Order
from domain.order_status import OrderStatus


class OrderService(Protocol):

    @abstractmethod
    def place_order(self, email: str) -> Order: ...

    @abstractmethod
    def list_customer_orders(self, email: str) -> list[Order]: ...

    @abstractmethod
    def list_restaurant_orders(
            self, restaurant_id: str, status: OrderStatus | None = None
    ) -> list[Order]: ...

    @abstractmethod
    def accept(
            self, restaurant_id: str, order_number: int, prep_minutes: int
    ) -> Order: ...

    @abstractmethod
    def reject(
            self, restaurant_id: str, order_number: int, reason: str
    ) -> Order: ...

    @abstractmethod
    def mark_ready(
            self, restaurant_id: str, order_number: int
    ) -> Order: ...

    @abstractmethod
    def cancel(
            self, email: str, order_number: int
    ) -> Order: ...

    @abstractmethod
    def assign_courier(
            self, order_number: int, courier: CourierInfo
    ) -> Order: ...

    @abstractmethod
    def pick_up(self, order_number: int) -> Order: ...

    @abstractmethod
    def deliver(self, order_number: int) -> Order: ...

    @abstractmethod
    def get_order(self, order_number: int) -> Order: ...