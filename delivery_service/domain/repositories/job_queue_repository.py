from abc import abstractmethod
from typing import Protocol

from domain.delivery_job import DeliveryJob


class JobQueueRepository(Protocol):
    @abstractmethod
    def list_waiting(self) -> list[DeliveryJob]: ...

    @abstractmethod
    def add(self, job: DeliveryJob) -> None: ...

    @abstractmethod
    def remove(self, order_number: int) -> None: ...
