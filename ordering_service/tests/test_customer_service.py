import pytest

from domain.address import Address
from domain.customer import Customer
from domain.district_map import DistrictMap
from domain.errors import CustomerExistsError, CustomerNotFoundError, InvalidEmailError, UnknownDistrictError
from domain.repositories.customer_repository import CustomerRepository
from domain.services.impl.customer_service_impl import CustomerServiceImpl
from domain.services.interfaces.customer_service import CustomerService

EMAIL = "ayse@example.com"
ADDRESS = Address("Kadıköy", "Moda Cad. 1")


class FakeCustomerRepository(CustomerRepository):
    def __init__(self) -> None:
        self._customers: dict[str, Customer] = {}

    def get(self, email: str) -> Customer | None:
        return self._customers.get(email)

    def save(self, customer: Customer) -> None:
        self._customers[customer.email] = customer


@pytest.fixture
def customers() -> CustomerRepository:
    return FakeCustomerRepository()


@pytest.fixture
def service(customers: CustomerRepository) -> CustomerService:
    districts = DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): 5.2}, same_district_km=2.0)
    return CustomerServiceImpl(customers, districts)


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
