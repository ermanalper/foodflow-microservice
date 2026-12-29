from abc import abstractmethod
from typing import Protocol

from domain.courier import Courier
from domain.current_job import CurrentJob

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

    @abstractmethod
    def pick_up(self, courier_id: str, order_number: int) -> Courier: ...

    @abstractmethod
    def deliver(self, courier_id: str, order_number: int) -> Courier: ...

    @abstractmethod
    def view_job(self, courier_id: str) -> CurrentJob | None: ...