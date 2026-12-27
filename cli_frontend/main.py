from clients.ordering_client import OrderingClient
from command_loop import CommandLoop
from controllers.customer_controller import CustomerController
from session import Session

ORDERING_URL = "http://127.0.0.1:8002"
TIMEOUT_SECONDS = 5.0


def main() -> None:
    session = Session()
    ordering = OrderingClient(ORDERING_URL, TIMEOUT_SECONDS)
    CommandLoop(session, CustomerController(ordering, session)).run()


if __name__ == "__main__":
    main()
