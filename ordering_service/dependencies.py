import os
from datetime import datetime
from pathlib import Path

from domain.clients.catalog_client import CatalogClient
from domain.clock import Clock
from domain.district_map import DistrictMap
from domain.repositories.customer_repository import CustomerRepository
from domain.repositories.district_repository import DistrictRepository
from domain.repositories.order_repository import OrderRepository
from domain.services.impl.customer_service_impl import CustomerServiceImpl
from domain.services.impl.order_service_impl import OrderServiceImpl
from domain.services.interfaces.customer_service import CustomerService
from domain.services.interfaces.order_service import OrderService
from infrastructure.clients.http_catalog_client import HttpCatalogClient
from infrastructure.dal.json_customer_repository import JsonCustomerRepository
from infrastructure.dal.json_district_repository import JsonDistrictRepository
from infrastructure.dal.json_order_repository import JsonOrderRepository
from infrastructure.system_clock import SystemClock
from domain.clients.delivery_client import DeliveryClient
from infrastructure.clients.http_delivery_client import HttpDeliveryClient

DATA_DIR = Path(__file__).parent / "data"
# Three calls must fit in the 5 seconds that the console client waits
CATALOG_TIMEOUT_SECONDS = 1.5
DELIVERY_TIMEOUT_SECONDS = 3.0

# Singleton instances
_district_repository_instance: DistrictRepository | None = None
_district_map_instance: DistrictMap | None = None
_customer_repository_instance: CustomerRepository | None = None
_order_repository_instance: OrderRepository | None = None
_catalog_client_instance: CatalogClient | None = None
_clock_instance: Clock | None = None
_customer_service_instance: CustomerService | None = None
_order_service_instance: OrderService | None = None
_delivery_client_instance: DeliveryClient | None = None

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


def get_order_repository() -> OrderRepository:
    global _order_repository_instance
    if _order_repository_instance is None:
        _order_repository_instance = JsonOrderRepository(DATA_DIR / "state" / "orders.json")
    return _order_repository_instance


def get_catalog_client() -> CatalogClient:
    global _catalog_client_instance
    if _catalog_client_instance is None:
        url = os.environ.get("CATALOG_URL", "http://127.0.0.1:8001")
        _catalog_client_instance = HttpCatalogClient(url, CATALOG_TIMEOUT_SECONDS)
    return _catalog_client_instance

def get_delivery_client() -> DeliveryClient:
    global _delivery_client_instance

    if _delivery_client_instance is None:
        url = os.environ.get(
            "DELIVERY_URL",
            "http://127.0.0.1:8003"
        )
        _delivery_client_instance = HttpDeliveryClient(
            url, DELIVERY_TIMEOUT_SECONDS
        )

    return _delivery_client_instance

def get_clock() -> Clock:
    global _clock_instance
    if _clock_instance is None:
        start_at = os.environ.get("FOODFLOW_TIME")
        _clock_instance = SystemClock(datetime.fromisoformat(start_at) if start_at else None)
    return _clock_instance


def get_customer_service() -> CustomerService:
    global _customer_service_instance
    if _customer_service_instance is None:
        _customer_service_instance = CustomerServiceImpl(
            customers=get_customer_repository(),
            catalog=get_catalog_client(),
            districts=get_district_map(),
            clock=get_clock(),
        )
    return _customer_service_instance


def get_order_service() -> OrderService:
    global _order_service_instance

    if _order_service_instance is None:
        _order_service_instance = OrderServiceImpl(
            customers=get_customer_repository(),
            orders=get_order_repository(),
            catalog=get_catalog_client(),
            delivery=get_delivery_client(),
            districts=get_district_map(),
            clock=get_clock(),
        )

    return _order_service_instance
