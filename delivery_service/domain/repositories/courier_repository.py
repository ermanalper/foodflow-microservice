from abc import abstractmethod
from typing import Protocol

from domain.courier import Courier


class CourierRepository(Protocol):
    @abstractmethod
    def get(self, courier_id: str) -> Courier | None: ...

    @abstractmethod
    def get_all(self) -> list[Courier]: ...

    @abstractmethod
    def save(self, courier: Courier) -> None: ...
