from abc import abstractmethod
from typing import Protocol

from domain.address import Address
from domain.customer import Customer


class CustomerService(Protocol):
    @abstractmethod
    def register(self, email: str, name: str, surname: str, address: Address) -> Customer: ...

    @abstractmethod
    def get_customer(self, email: str) -> Customer: ...