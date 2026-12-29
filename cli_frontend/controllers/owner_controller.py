from decimal import Decimal, InvalidOperation
from typing import Any

from clients.catalog_client import CatalogClient
from clients.ordering_client import OrderingClient
from session import Role, Session

AVAILABILITY = {"on": True, "true": True, "yes": True, "off": False, "false": False, "no": False}


# Thin CLI controller for restaurant owner commands (UC8 Manage Menu, UC9/UC14 Order Management).
# No business rules here: only parses input format, calls one service operation, and prints the answer (BR-9).
class OwnerController:
    def __init__(self, catalog: CatalogClient, ordering: OrderingClient, session: Session) -> None:
        self._catalog = catalog
        self._ordering = ordering
        self._session = session

    def log_in(self, restaurant_id: str, pin: str) -> None:
        logged_in = self._catalog.login_owner(restaurant_id, pin)
        self._session.log_in(Role.OWNER, logged_in)
        print(f"Success: logged in as the owner of restaurant {logged_in}.")

    def add_menu_item(self, name: str, category: str, price: str) -> None:
        restaurant_id = self._session.require(Role.OWNER)
        amount = self._to_price(price)
        if amount is None:
            return
        item = self._catalog.add_menu_item(restaurant_id, name, category, str(amount))
        print(f"Added {item['id']} {item['name']} ({item['category']}, {Decimal(item['price']):.2f} TL).")

    def change_price(self, item_id: str, price: str) -> None:
        restaurant_id = self._session.require(Role.OWNER)
        amount = self._to_price(price)
        if amount is None:
            return
        item = self._catalog.update_menu_item(restaurant_id, item_id, {"price": str(amount)})
        print(f"Updated {item['id']} price to {Decimal(item['price']):.2f} TL.")

    def set_available(self, item_id: str, available: str) -> None:
        restaurant_id = self._session.require(Role.OWNER)
        flag = AVAILABILITY.get(available.lower())
        if flag is None:
            print("Availability must be on or off.")
            return
        item = self._catalog.update_menu_item(restaurant_id, item_id, {"available": flag})
        status = "available" if item["available"] else "unavailable"
        print(f"Updated {item['id']}: {status}.")

    # Only checks that it is a finite number; BR-1 (positive price) lives in the catalog service.
    def _to_price(self, price: str) -> Decimal | None:
        try:
            amount = Decimal(price)
            if not amount.is_finite():
                raise InvalidOperation
            return amount
        except InvalidOperation:
            print("Price must be a number, e.g. 180 or 99.90.")
            return None

    def show_new_orders(self) -> None:
        restaurant_id = self._session.require(Role.OWNER)
        orders = self._ordering.list_restaurant_orders(
            restaurant_id, "PLACED"
        )

        if not orders:
            print("No new orders.")
            return

        self._print_orders(orders)

    def show_open_orders(self) -> None:
        restaurant_id = self._session.require(Role.OWNER)
        orders = self._ordering.list_restaurant_orders(
            restaurant_id
        )

        if not orders:
            print("No open orders.")
            return

        self._print_orders(orders)

    def _print_orders(self, orders: list[dict[str, Any]]) -> None:
        for order in orders:
            print(f"\nOrder: {order['order_number']}")
            print(f"Status: {order['status']}")
            print(f"Deliver to: {order['street']}, {order['district']}")

            for line in order["lines"]:
                print(f"  {line['quantity']} x {line['name']}")

            print(f"Total: {Decimal(order['total']):.2f} TL")
            print(f"Courier: {order['courier_name'] or 'Not assigned'}")

    def accept_order(
            self, order_number: str, prep_minutes: str
    ) -> None:
        restaurant_id = self._session.require(Role.OWNER)

        try:
            number = int(order_number)
            minutes = int(prep_minutes)
        except ValueError:
            print("Order number and preparation time must be integers.")
            return

        order = self._ordering.accept(
            restaurant_id, number, minutes
        )

        print(f"Order {number}: {order['status']}")

        if order["courier_name"] is None:
            print("Waiting for a courier.")
        else:
            print(f"Courier: {order['courier_name']}")

    def reject_order(
            self, order_number: str, reason: str
    ) -> None:
        restaurant_id = self._session.require(Role.OWNER)

        try:
            number = int(order_number)
        except ValueError:
            print("Order number must be an integer.")
            return

        order = self._ordering.reject(
            restaurant_id, number, reason
        )

        print(f"Order {number}: {order['status']}")

    def mark_ready(self, order_number: str) -> None:
        restaurant_id = self._session.require(Role.OWNER)

        try:
            number = int(order_number)
        except ValueError:
            print("Order number must be an integer.")
            return

        order = self._ordering.mark_ready(
            restaurant_id, number
        )

        print(f"Order {number}: {order['status']}")