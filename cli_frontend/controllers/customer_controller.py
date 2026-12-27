from clients.ordering_client import OrderingClient
from session import Role, Session


class CustomerController:
    def __init__(self, ordering: OrderingClient, session: Session) -> None:
        self._ordering = ordering
        self._session = session

    def register(self) -> None:
        print("\n--- NEW CUSTOMER REGISTRATION ---")
        customer = self._ordering.register(
            {
                "name": input("Name: ").strip(),
                "surname": input("Surname: ").strip(),
                "email": input("Email address: ").strip(),
                "district": input("District: ").strip(),
                "street": input("Street: ").strip(),
            }
        )
        self._session.log_in(Role.CUSTOMER, customer["email"])
        print(f"Success: Welcome to FoodFlow, {customer['name']}")

    def log_in(self) -> None:
        print("\n--- LOGIN AS EXISTING CUSTOMER ---")
        email = input("Email: ").strip()
        if not email:  # an empty email would be another URL: /customers/
            print("The email address is required.")
            return
        customer = self._ordering.get_customer(email)
        self._session.log_in(Role.CUSTOMER, customer["email"])
        print(f"Success: Welcome to FoodFlow, {customer['name']}")
