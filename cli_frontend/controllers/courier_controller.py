from typing import Any

from clients.delivery_client import DeliveryClient
from session import Role, Session


# No business rules here: only calls one service operation and prints the answer (BR-9).
class CourierController:
    def __init__(self, delivery: DeliveryClient, session: Session) -> None:
        self._delivery = delivery
        self._session = session

    def log_in(self, courier_id: str, pin: str) -> None:
        logged_in = self._delivery.login(courier_id, pin)
        self._session.log_in(Role.COURIER, logged_in)
        print(f"Success: logged in as courier {logged_in}.")

    def go_online(self) -> None:
        courier = self._delivery.go_online(self._session.require(Role.COURIER))
        print(f"You are online in {courier['district']}.")
        self._print_current_order(courier)

    def go_offline(self) -> None:
        self._delivery.go_offline(self._session.require(Role.COURIER))
        print("You are offline.")

    def show_job(self) -> None:
        courier_id = self._session.require(Role.COURIER)
        job = self._delivery.get_job(courier_id)

        if job is None:
            print("You have no active job.")
            return

        print(f"Order: {job['order_number']}")
        print(f"Status: {job['order_status']}")
        print(f"Restaurant: {job['restaurant_name']}")
        print(
            f"Deliver to: {job['delivery_street']}, "
            f"{job['delivery_district']}"
        )

    def pick_up(self, order_number: str) -> None:
        courier_id = self._session.require(Role.COURIER)
        number = self._to_order_number(order_number)
        if number is None:
            return
        self._delivery.pick_up(courier_id, number)
        print(f"Order {number}: PICKED_UP")

    def deliver(self, order_number: str) -> None:
        courier_id = self._session.require(Role.COURIER)
        number = self._to_order_number(order_number)
        if number is None:
            return
        courier = self._delivery.deliver(courier_id, number)
        print(f"Order {number}: DELIVERED")
        print(f"You are now in {courier['district']}.")
        self._print_current_order(courier)

    def _print_current_order(self, courier: dict[str, Any]) -> None:
        if courier["active_order_number"] is not None:
            print(f"Your current order: {courier['active_order_number']}")

    def _to_order_number(self, order_number: str) -> int | None:
        try:
            return int(order_number)
        except ValueError:
            print("Order number must be an integer.")
            return None
