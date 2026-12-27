from abc import abstractmethod
from typing import Protocol

from domain.order import Order


class OrderService(Protocol):
    @abstractmethod
    def place_order(self, email: str) -> Order: ...
