from typing import Protocol

from domain.customer import Customer


class CustomerRepository(Protocol):
    def get(self, email: str) -> Customer | None: ...

    def save(self, customer: Customer) -> None: ...
