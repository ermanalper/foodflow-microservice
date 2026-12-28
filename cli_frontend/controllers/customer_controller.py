from decimal import Decimal
from typing import Any

from clients.catalog_client import CatalogClient
from clients.ordering_client import OrderingClient
from session import Role, Session


class CustomerController:
    def __init__(self, catalog: CatalogClient, ordering: OrderingClient, session: Session) -> None:
        self._catalog = catalog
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

    def list_restaurants(self, cuisine: str | None, district: str | None) -> None:
        restaurants = self._catalog.list_restaurants(cuisine, district)
        if not restaurants:
            print("No restaurant matches your filters.")
        for r in restaurants:
            print(
                f"{r['id']:<4} {r['name']:<20} {r['cuisine']:<12} {r['district']:<12} "
                f"min. {Decimal(r['min_basket']):>7.2f} TRY  {'OPEN' if r['is_open'] else 'CLOSED'}"
            )

    def show_menu(self, restaurant_id: str) -> None:
        by_category: dict[str, list[dict[str, Any]]] = {}
        for item in self._catalog.get_menu(restaurant_id):
            by_category.setdefault(item["category"], []).append(item)
        if not by_category:
            print("This menu is empty.")
        for category, items in by_category.items():
            print(f"\n[{category}]")
            for item in items:
                unavailable = "" if item["available"] else "  UNAVAILABLE"
                print(f"  {item['id']:<7} {item['name']:<24} {Decimal(item['price']):>8.2f} TRY{unavailable}")

    def show_cart(self) -> None:
        cart = self._ordering.get_cart(self._session.require(Role.CUSTOMER))
        if not cart["lines"]:
            print("Your cart is empty.")
            return
        print(f"Cart - {cart['restaurant_name']}")
        for line in cart["lines"]:
            print(
                f"  {line['item_id']:<7} {line['name']:<24} {line['quantity']:>2} x {Decimal(line['price']):>8.2f} "
                f"= {Decimal(line['line_total']):>9.2f} TRY"
            )
        for label, amount in (("Subtotal", "subtotal"), ("Delivery fee", "delivery_fee"), ("Total", "total")):
            print(f"  {label:<48} {Decimal(cart[amount]):>9.2f} TRY")

    def add_item(self, item_id: str, quantity: str) -> None:
        email = self._session.require(Role.CUSTOMER)
        count = self._to_count(quantity)
        if count is None:
            return
        restaurant_id = item_id.split("-")[0]  # R01-05 is an item of R01
        cart = self._ordering.add_to_cart(email, restaurant_id, item_id, count)
        name = next(line["name"] for line in cart["lines"] if line["item_id"] == item_id)
        print(f"Added {count} x {name}. Cart subtotal: {Decimal(cart['subtotal']):.2f} TRY")

    def change_quantity(self, item_id: str, quantity: str) -> None:
        email = self._session.require(Role.CUSTOMER)
        count = self._to_count(quantity)
        if count is None:
            return
        cart = self._ordering.change_quantity(email, item_id, count)
        print(f"Quantity updated. Cart subtotal: {Decimal(cart['subtotal']):.2f} TRY")

    def remove_item(self, item_id: str) -> None:
        cart = self._ordering.remove_from_cart(self._session.require(Role.CUSTOMER), item_id)
        print(f"Item removed. Cart subtotal: {Decimal(cart['subtotal']):.2f} TRY")

    def clear_cart(self) -> None:
        self._ordering.clear_cart(self._session.require(Role.CUSTOMER))
        print("Your cart is now empty.")

    def place_order(self) -> None:
        order = self._ordering.place_order(self._session.require(Role.CUSTOMER))
        print(f"\n--- RECEIPT: ORDER {order['order_number']} ---")
        print(f"Restaurant: {order['restaurant_name']}")
        print(f"Deliver to: {order['street']}, {order['district']}")
        for line in order["lines"]:
            print(
                f"  {line['item_id']:<7} {line['name']:<24} {line['quantity']:>2} x {Decimal(line['price']):>8.2f} "
                f"= {Decimal(line['line_total']):>9.2f} TRY"
            )
        for label, amount in (("Subtotal", "subtotal"), ("Delivery fee", "delivery_fee"), ("Total", "total")):
            print(f"  {label:<48} {Decimal(order[amount]):>9.2f} TRY")
        print(f"Payment: {order['payment_method']}")
        print(f"Status: {order['status']}")

    def show_orders(self) -> None:
        email = self._session.require(Role.CUSTOMER)
        orders = self._ordering.list_customer_orders(email)

        if not orders:
            print("You have no orders.")
            return

        print("\n--- MY ORDERS ---")

        for order in orders:
            print(f"\nOrder: {order['order_number']}")
            print(f"Restaurant: {order['restaurant_name']}")
            print(f"Status: {order['status']}")
            print(f"Subtotal: {Decimal(order['subtotal']):.2f} TRY")
            print(f"Delivery fee: {Decimal(order['delivery_fee']):.2f} TRY")
            print(f"Total: {Decimal(order['total']):.2f} TRY")

            courier_name = order["courier_name"]
            courier_id = order["courier_id"]

            if courier_name is None:
                print("Courier: Not assigned")
            else:
                print(f"Courier: {courier_name} ({courier_id})")

    # Only checks that it is a number; the allowed range is a rule of the ordering service (BR-1)
    def _to_count(self, quantity: str) -> int | None:
        try:
            return int(quantity)
        except ValueError:
            print("The quantity must be a whole number, e.g. 2.")
            return None

    def cancel_order(self, order_number: str) -> None:
        email = self._session.require(Role.CUSTOMER)

        try:
            number = int(order_number)
        except ValueError:
            print("Order number must be an integer.")
            return

        order = self._ordering.cancel(email, number)

        print(f"Order {number}: {order['status']}")
