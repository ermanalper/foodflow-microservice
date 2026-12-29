from abc import abstractmethod
from typing import Protocol


class OrderingClient(Protocol):
    @abstractmethod
    def mark_picked_up(self, order_number: int) -> None: ...

    @abstractmethod
    def mark_delivered(self, order_number: int) -> None: ...

    @abstractmethod
    def assign_courier(self, order_number: int, courier_id: str, courier_name: str) -> None: ...

    @abstractmethod
    def get_order_status(self, order_number: int) -> str: ...