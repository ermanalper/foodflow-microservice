from decimal import Decimal, InvalidOperation

from clients.catalog_client import CatalogClient
from clients.ordering_client import OrderingClient
from session import Role, Session

AVAILABILITY = {"on": True, "true": True, "yes": True, "off": False, "false": False, "no": False}


# Thin CLI controller for restaurant owner commands (UC8 Manage Menu; F11 order commands come next).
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
        print(f"Added {item['id']} {item['name']} ({item['category']}, {Decimal(item['price']):.2f} TRY).")

    def change_price(self, item_id: str, price: str) -> None:
        restaurant_id = self._session.require(Role.OWNER)
        amount = self._to_price(price)
        if amount is None:
            return
        item = self._catalog.update_menu_item(restaurant_id, item_id, {"price": str(amount)})
        print(f"Updated {item['id']} price to {Decimal(item['price']):.2f} TRY.")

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