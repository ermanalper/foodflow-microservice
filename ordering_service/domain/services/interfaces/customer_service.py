from typing import Protocol

from domain.address import Address
from domain.customer import Customer


class CustomerService(Protocol):
    def register(self, email: str, name: str, surname: str, address: Address) -> Customer: ...
