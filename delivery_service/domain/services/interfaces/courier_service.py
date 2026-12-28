from abc import abstractmethod
from typing import Protocol

from domain.courier import Courier


class CourierService(Protocol):
    @abstractmethod
    def login(self, courier_id: str, pin: str) -> Courier: ...

    @abstractmethod
    def go_online(self, courier_id: str) -> Courier: ...

    @abstractmethod
    def go_offline(self, courier_id: str) -> Courier: ...

    @abstractmethod
    def assign(
        self,
        order_number: int,
        restaurant_name: str,
        restaurant_district: str,
        delivery_district: str,
        delivery_street: str,
    ) -> Courier | None: ...
