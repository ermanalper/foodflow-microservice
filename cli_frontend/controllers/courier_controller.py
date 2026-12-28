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
        if courier["active_order_number"] is not None:
            print(f"Your current order: {courier['active_order_number']}")

    def go_offline(self) -> None:
        self._delivery.go_offline(self._session.require(Role.COURIER))
        print("You are offline.")
