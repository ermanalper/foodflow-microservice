from abc import abstractmethod
from typing import Protocol

from domain.address import Address
from domain.cart_summary import CartSummary
from domain.customer import Customer


class CustomerService(Protocol):
    @abstractmethod
    def register(self, email: str, name: str, surname: str, address: Address) -> Customer: ...

    @abstractmethod
    def get_customer(self, email: str) -> Customer: ...

    @abstractmethod
    def view_cart(self, email: str) -> CartSummary: ...

    @abstractmethod
    def add_to_cart(self, email: str, restaurant_id: str, item_id: str, quantity: int) -> CartSummary: ...

    @abstractmethod
    def change_quantity(self, email: str, item_id: str, quantity: int) -> CartSummary: ...

    @abstractmethod
    def remove_from_cart(self, email: str, item_id: str) -> CartSummary: ...

    @abstractmethod
    def clear_cart(self, email: str) -> CartSummary: ...
