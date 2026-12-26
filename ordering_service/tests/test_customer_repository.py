"""What every CustomerRepository must do. Only the fixture knows the implementation."""

from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import pytest

from domain.address import Address
from domain.customer import Customer
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.repositories.customer_repository import CustomerRepository
from domain.restaurant_info import RestaurantInfo
from infrastructure.dal.json_customer_repository import JsonCustomerRepository

OpenRepository = Callable[[], CustomerRepository]


@pytest.fixture
def open_repository(tmp_path: Path) -> OpenRepository:
    """Every call opens the same storage again, like a restart of the service."""
    return lambda: JsonCustomerRepository(tmp_path / "state" / "customers.json")


@pytest.fixture
def repository(open_repository: OpenRepository) -> CustomerRepository:
    return open_repository()


def make_customer(email: str = "ayse@example.com", name: str = "Ayşe") -> Customer:
    return Customer(email, name, "Yılmaz", Address("Kadıköy", "Moda Cad. 1"))


def add_to_cart(customer: Customer, item_id: str, quantity: int) -> None:
    restaurant = RestaurantInfo("R1", "Kebapçı", "Kadıköy", Money(Decimal("150.00")), True)
    customer.cart.add_item(restaurant, MenuItemInfo(item_id, "Ayran", Money(Decimal("20.00")), True), quantity)


def load(repository: CustomerRepository, email: str = "ayse@example.com") -> Customer:
    customer = repository.get(email)
    assert customer is not None
    return customer


def test_unknown_email_gives_none(repository: CustomerRepository) -> None:
    assert repository.get("ayse@example.com") is None

    repository.save(make_customer())
    assert repository.get("mehmet@example.com") is None


def test_saved_customer_can_be_read(repository: CustomerRepository) -> None:
    repository.save(make_customer())

    customer = load(repository)
    assert customer.email == "ayse@example.com"
    assert customer.name == "Ayşe"
    assert customer.surname == "Yılmaz"
    assert customer.address == Address("Kadıköy", "Moda Cad. 1")
    assert customer.cart.is_empty()


def test_customers_are_kept_apart(repository: CustomerRepository) -> None:
    repository.save(make_customer())
    repository.save(make_customer("mehmet@example.com", "Mehmet"))

    assert load(repository).name == "Ayşe"
    assert load(repository, "mehmet@example.com").name == "Mehmet"


def test_saving_the_same_email_replaces_the_customer(repository: CustomerRepository) -> None:
    repository.save(make_customer(name="Ayşe"))
    repository.save(make_customer(name="Ayşe Nur"))

    assert load(repository).name == "Ayşe Nur"


def test_customer_and_cart_survive_a_restart(open_repository: OpenRepository) -> None:  # BR-18
    customer = make_customer()
    add_to_cart(customer, "M1", 2)
    add_to_cart(customer, "M2", 5)
    open_repository().save(customer)

    restored = load(open_repository())
    assert restored.name == "Ayşe"
    assert restored.cart.restaurant_id == "R1"
    assert [(line.item_id, line.quantity) for line in restored.cart.lines] == [("M1", 2), ("M2", 5)]


def test_change_that_is_not_saved_is_lost(repository: CustomerRepository) -> None:
    customer = make_customer()
    repository.save(customer)

    add_to_cart(customer, "M1", 1)
    add_to_cart(load(repository), "M1", 1)

    assert load(repository).cart.is_empty()
