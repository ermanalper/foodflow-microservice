from domain.address import Address
from domain.customer import Customer
from domain.district_map import DistrictMap
from domain.errors import CustomerExistsError, UnknownDistrictError, CustomerNotFoundError
from domain.repositories.customer_repository import CustomerRepository
from domain.services.interfaces.customer_service import CustomerService


class CustomerServiceImpl(CustomerService):
    def __init__(self, customers: CustomerRepository, districts: DistrictMap) -> None:
        self._customers = customers
        self._districts = districts

    def register(self, email: str, name: str, surname: str, address: Address) -> Customer:
        if not self._districts.contains(address.district):
            raise UnknownDistrictError(f"We do not deliver to {address.district}.")
        if self._customers.get(email) is not None:  # BR-8
            raise CustomerExistsError(f"{email} is already registered.")
        customer = Customer(email, name, surname, address)
        self._customers.save(customer)
        return customer

    def get_customer(self, email: str) -> Customer:
        customer = self._customers.get(email)
        if customer is None:
            raise CustomerNotFoundError(f"Customer with email: {email} is not found")
        return customer