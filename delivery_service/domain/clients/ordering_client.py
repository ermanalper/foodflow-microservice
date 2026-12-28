from abc import abstractmethod
from typing import Protocol


class OrderingClient(Protocol):
    @abstractmethod
    def assign_courier(self, order_number: int, courier_id: str, courier_name: str) -> None: ...
