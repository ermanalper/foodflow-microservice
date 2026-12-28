from clients.catalog_client import CatalogClient
from clients.delivery_client import DeliveryClient
from clients.ordering_client import OrderingClient
from command_loop import CommandLoop
from controllers.courier_controller import CourierController
from controllers.customer_controller import CustomerController
from controllers.owner_controller import OwnerController
from session import Session

CATALOG_URL = "http://127.0.0.1:8001"
ORDERING_URL = "http://127.0.0.1:8002"
DELIVERY_URL = "http://127.0.0.1:8003"
TIMEOUT_SECONDS = 5.0


def main() -> None:
    session = Session()
    catalog = CatalogClient(CATALOG_URL, TIMEOUT_SECONDS)
    ordering = OrderingClient(ORDERING_URL, TIMEOUT_SECONDS)
    delivery = DeliveryClient(DELIVERY_URL, TIMEOUT_SECONDS)
    CommandLoop(
        session,
        CustomerController(catalog, ordering, session),
        OwnerController(catalog, ordering, session),
        CourierController(delivery, session),
    ).run()


if __name__ == "__main__":
    main()
