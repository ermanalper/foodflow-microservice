from datetime import datetime
from decimal import Decimal

import pytest

from domain.address import Address
from domain.clients.catalog_client import CatalogClient
from domain.clock import Clock
from domain.customer import Customer
from domain.district_map import DistrictMap
from domain.errors import (
    CustomerExistsError,
    CustomerNotFoundError,
    DomainError,
    InvalidEmailError,
    InvalidQuantityError,
    ItemNotInCartError,
    ItemUnavailableError,
    MenuItemNotFoundError,
    MultipleRestaurantsError,
    RestaurantClosedError,
    ServiceUnavailableError,
    UnknownDistrictError,
)
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.repositories.customer_repository import CustomerRepository
from domain.restaurant_info import RestaurantInfo
from domain.services.impl.customer_service_impl import CustomerServiceImpl
from domain.services.interfaces.customer_service import CustomerService

EMAIL = "ayse@example.com"
ADDRESS = Address("Kadıköy", "Moda Cad. 1")
NOW = datetime(2026, 11, 23, 15, 0)


class FakeCustomerRepository(CustomerRepository):
    def __init__(self) -> None:
        self._customers: dict[str, Customer] = {}

    def get(self, email: str) -> Customer | None:
        return self._customers.get(email)

    def save(self, customer: Customer) -> None:
        self._customers[customer.email] = customer


# R01 and R02 are open, R03 is closed
class FakeCatalogClient(CatalogClient):
    def __init__(self) -> None:
        self.answers = True
        self.price = Money(Decimal("140.50"))

    def get_restaurant(self, restaurant_id: str, at: datetime) -> RestaurantInfo:
        assert at == NOW
        return RestaurantInfo(restaurant_id, "Usta", "Üsküdar", Money(Decimal("150")), restaurant_id != "R03")

    def get_menu(self, restaurant_id: str) -> dict[str, MenuItemInfo]:
        if not self.answers:
            raise ServiceUnavailableError("no answer")
        items = [
            MenuItemInfo(f"{restaurant_id}-01", "Lahmacun", self.price, True),
            MenuItemInfo(f"{restaurant_id}-02", "Ayran", Money(Decimal("40.00")), False),
            MenuItemInfo(f"{restaurant_id}-03", "Pide", Money(Decimal("100.00")), True),
        ]
        return {item.item_id: item for item in items}


class FixedClock(Clock):
    def now(self) -> datetime:
        return NOW


@pytest.fixture
def catalog() -> FakeCatalogClient:
    return FakeCatalogClient()


@pytest.fixture
def customers() -> CustomerRepository:
    return FakeCustomerRepository()


@pytest.fixture
def service(customers: CustomerRepository, catalog: FakeCatalogClient) -> CustomerService:
    districts = DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): 5.2}, same_district_km=2.0)
    return CustomerServiceImpl(customers, catalog, districts, FixedClock())


def test_register_returns_and_saves_the_customer(service: CustomerService, customers: CustomerRepository) -> None:
    customer = service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)

    assert (customer.email, customer.name, customer.surname) == (EMAIL, "Ayşe", "Yılmaz")
    assert customer.address == ADDRESS
    assert customers.get(EMAIL) is customer


def test_registered_email_is_refused_and_the_first_customer_stays(  # BR-8
    service: CustomerService, customers: CustomerRepository
) -> None:
    first = service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)

    with pytest.raises(CustomerExistsError):
        service.register(EMAIL, "Fatma", "Demir", ADDRESS)
    assert customers.get(EMAIL) is first


def test_get_customer_returns_the_registered_customer(service: CustomerService) -> None:
    customer = service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)

    assert service.get_customer(EMAIL) is customer


def test_unknown_email_is_not_found(service: CustomerService) -> None:
    with pytest.raises(CustomerNotFoundError):
        service.get_customer(EMAIL)


def test_unknown_district_is_refused(service: CustomerService, customers: CustomerRepository) -> None:
    with pytest.raises(UnknownDistrictError):
        service.register(EMAIL, "Ayşe", "Yılmaz", Address("Ankara", "Atatürk Blv. 1"))
    assert customers.get(EMAIL) is None


def test_invalid_email_is_refused(service: CustomerService, customers: CustomerRepository) -> None:  # BR-8
    with pytest.raises(InvalidEmailError):
        service.register("ayse.example.com", "Ayşe", "Yılmaz", ADDRESS)
    assert customers.get("ayse.example.com") is None


def lines_of(customers: CustomerRepository) -> list[tuple[str, int]]:
    customer = customers.get(EMAIL)
    assert customer is not None
    return [(line.item_id, line.quantity) for line in customer.cart.lines]


def test_add_to_cart_gives_the_totals(service: CustomerService, customers: CustomerRepository) -> None:  # CO1, BR-3
    service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)

    service.add_to_cart(EMAIL, "R01", "R01-01", 1)
    cart = service.add_to_cart(EMAIL, "R01", "R01-01", 2)

    assert cart.restaurant is not None and cart.restaurant.id == "R01"
    assert [(line.name, line.quantity) for line in cart.lines] == [("Lahmacun", 3)]
    assert cart.subtotal() == Money(Decimal("421.50"))
    assert cart.delivery_fee == Money(Decimal("57.00"))  # BR-12: 15 + 7 x 6 started kilometres
    assert cart.total() == Money(Decimal("478.50"))
    assert lines_of(customers) == [("R01-01", 3)]


@pytest.mark.parametrize(
    ("restaurant_id", "item_id", "quantity", "error"),
    [
        ("R01", "R01-99", 1, MenuItemNotFoundError),
        ("R01", "R01-02", 1, ItemUnavailableError),  # BR-17
        ("R01", "R01-01", 21, InvalidQuantityError),  # BR-1
        ("R02", "R02-01", 1, MultipleRestaurantsError),  # BR-2
        ("R03", "R03-01", 1, RestaurantClosedError),  # BR-10
    ],
)
def test_refused_item_leaves_the_cart_unchanged(
    service: CustomerService,
    customers: CustomerRepository,
    restaurant_id: str,
    item_id: str,
    quantity: int,
    error: type[DomainError],
) -> None:
    service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)
    service.add_to_cart(EMAIL, "R01", "R01-01", 1)

    with pytest.raises(error):
        service.add_to_cart(EMAIL, restaurant_id, item_id, quantity)
    assert lines_of(customers) == [("R01-01", 1)]


def test_cart_is_unchanged_if_the_catalog_does_not_answer(
    service: CustomerService, customers: CustomerRepository, catalog: FakeCatalogClient
) -> None:
    service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)
    catalog.answers = False

    with pytest.raises(ServiceUnavailableError):
        service.add_to_cart(EMAIL, "R01", "R01-01", 1)
    assert lines_of(customers) == []


def test_unknown_customer_has_no_cart(service: CustomerService) -> None:
    with pytest.raises(CustomerNotFoundError):
        service.view_cart(EMAIL)
    with pytest.raises(CustomerNotFoundError):
        service.add_to_cart(EMAIL, "R01", "R01-01", 1)


def test_view_cart_uses_the_current_prices(service: CustomerService, catalog: FakeCatalogClient) -> None:  # CO5, BR-17
    service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)
    service.add_to_cart(EMAIL, "R01", "R01-01", 2)
    catalog.price = Money(Decimal("150.00"))

    cart = service.view_cart(EMAIL)

    assert cart.restaurant is not None and cart.restaurant.id == "R01"
    assert [(line.item_id, line.quantity) for line in cart.lines] == [("R01-01", 2)]
    assert cart.subtotal() == Money(Decimal("300.00"))
    assert cart.total() == Money(Decimal("357.00"))


def test_empty_cart_costs_nothing_and_needs_no_catalog(service: CustomerService, catalog: FakeCatalogClient) -> None:
    service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)
    catalog.answers = False

    cart = service.view_cart(EMAIL)

    assert (cart.restaurant, cart.lines, cart.total()) == (None, [], Money(Decimal("0")))


@pytest.fixture
def filled(service: CustomerService) -> CustomerService:
    service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)
    service.add_to_cart(EMAIL, "R01", "R01-01", 2)
    service.add_to_cart(EMAIL, "R01", "R01-03", 1)
    return service


def test_change_quantity(filled: CustomerService, customers: CustomerRepository) -> None:  # CO2
    cart = filled.change_quantity(EMAIL, "R01-01", 20)

    assert cart.subtotal() == Money(Decimal("2910.00"))
    assert lines_of(customers) == [("R01-01", 20), ("R01-03", 1)]


def test_remove_item(filled: CustomerService, customers: CustomerRepository) -> None:  # CO3
    cart = filled.remove_from_cart(EMAIL, "R01-01")

    assert cart.subtotal() == Money(Decimal("100.00"))
    assert lines_of(customers) == [("R01-03", 1)]


def test_cart_without_its_last_item_is_free_for_another_restaurant(filled: CustomerService) -> None:  # CO3, BR-2
    filled.remove_from_cart(EMAIL, "R01-01")
    cart = filled.remove_from_cart(EMAIL, "R01-03")

    assert (cart.restaurant, cart.lines, cart.total()) == (None, [], Money(Decimal("0")))
    assert filled.add_to_cart(EMAIL, "R02", "R02-01", 1).restaurant is not None


def test_clear_cart_needs_no_catalog(  # CO4
    filled: CustomerService, customers: CustomerRepository, catalog: FakeCatalogClient
) -> None:
    catalog.answers = False

    cart = filled.clear_cart(EMAIL)

    assert (cart.restaurant, cart.lines, cart.total()) == (None, [], Money(Decimal("0")))
    assert lines_of(customers) == []


def test_refused_change_leaves_the_cart_unchanged(
    filled: CustomerService, customers: CustomerRepository, catalog: FakeCatalogClient
) -> None:
    with pytest.raises(InvalidQuantityError):  # BR-1
        filled.change_quantity(EMAIL, "R01-01", 21)
    with pytest.raises(ItemNotInCartError):
        filled.change_quantity(EMAIL, "R01-02", 1)
    with pytest.raises(ItemNotInCartError):
        filled.remove_from_cart(EMAIL, "R01-02")
    catalog.answers = False
    with pytest.raises(ServiceUnavailableError):
        filled.change_quantity(EMAIL, "R01-01", 5)
    with pytest.raises(ServiceUnavailableError):
        filled.remove_from_cart(EMAIL, "R01-01")

    assert lines_of(customers) == [("R01-01", 2), ("R01-03", 1)]


def test_empty_cart_has_no_item_to_change(service: CustomerService) -> None:
    service.register(EMAIL, "Ayşe", "Yılmaz", ADDRESS)

    with pytest.raises(ItemNotInCartError):
        service.change_quantity(EMAIL, "R01-01", 1)
