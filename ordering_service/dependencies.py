from pathlib import Path

from domain.district_map import DistrictMap
from domain.repositories.customer_repository import CustomerRepository
from domain.repositories.district_repository import DistrictRepository
from domain.services.impl.customer_service_impl import CustomerServiceImpl
from domain.services.interfaces.customer_service import CustomerService
from infrastructure.dal.json_customer_repository import JsonCustomerRepository
from infrastructure.dal.json_district_repository import JsonDistrictRepository

DATA_DIR = Path(__file__).parent / "data"

# Singleton instances
_district_repository_instance: DistrictRepository | None = None
_district_map_instance: DistrictMap | None = None
_customer_repository_instance: CustomerRepository | None = None
_customer_service_instance: CustomerService | None = None


def get_district_repository() -> DistrictRepository:
    global _district_repository_instance
    if _district_repository_instance is None:
        _district_repository_instance = JsonDistrictRepository(DATA_DIR / "districts.json")
    return _district_repository_instance


def get_district_map() -> DistrictMap:
    global _district_map_instance
    if _district_map_instance is None:
        _district_map_instance = get_district_repository().load()
    return _district_map_instance


def get_customer_repository() -> CustomerRepository:
    global _customer_repository_instance
    if _customer_repository_instance is None:
        _customer_repository_instance = JsonCustomerRepository(DATA_DIR / "state" / "customers.json")
    return _customer_repository_instance


def get_customer_service() -> CustomerService:
    global _customer_service_instance
    if _customer_service_instance is None:
        _customer_service_instance = CustomerServiceImpl(
            customers=get_customer_repository(),
            districts=get_district_map(),
        )
    return _customer_service_instance
