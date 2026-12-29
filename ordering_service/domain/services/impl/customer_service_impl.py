from decimal import Decimal

from domain.address import Address
from domain.cart import Cart
from domain.cart_summary import CartSummary
from domain.clients.catalog_client import CatalogClient
from domain.clock import Clock
from domain.customer import Customer
from domain.district_map import DistrictMap
from domain.errors import CustomerExistsError, CustomerNotFoundError, MenuItemNotFoundError, UnknownDistrictError
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.repositories.customer_repository import CustomerRepository
from domain.restaurant_info import RestaurantInfo
from domain.services.interfaces.customer_service import CustomerService


# GRASP Controller (UC1, UC5); SOLID DIP: depends on repository, CatalogClient, and Clock interfaces.
class CustomerServiceImpl(CustomerService):
    def __init__(
        self, customers: CustomerRepository, catalog: CatalogClient, districts: DistrictMap, clock: Clock
    ) -> None:
        self._customers = customers
        self._catalog = catalog
        self._districts = districts
        self._clock = clock

    def register(self, email: str, name: str, surname: str, address: Address) -> Customer:
        if not self._districts.contains(address.district):
            raise UnknownDistrictError(f"We do not deliver to {address.district}.")
        if self._customers.get(email) is not None:  # BR-8
            raise CustomerExistsError(f"{email} is already registered.")
        customer = Customer(email, name, surname, address)
        self._customers.save(customer)
        return customer

    def get_customer(self, email: str) -> Customer:
        customer = self._customers.get(email)
        if customer is None:
            raise CustomerNotFoundError(f"Customer with email: {email} is not found")
        return customer

    def view_cart(self, email: str) -> CartSummary:
        customer = self.get_customer(email)
        restaurant, menu = self._ask_catalog(customer.cart)
        return self._summarize(customer, restaurant, menu)

    # The catalog is asked first, so nothing is changed if it does not answer
    def add_to_cart(self, email: str, restaurant_id: str, item_id: str, quantity: int) -> CartSummary:
        customer = self.get_customer(email)
        restaurant = self._catalog.get_restaurant(restaurant_id, self._clock.now())
        menu = self._catalog.get_menu(restaurant_id)
        item = menu.get(item_id)
        if item is None:
            raise MenuItemNotFoundError(f"Item {item_id} is not on the menu.")
        customer.cart.add_item(restaurant, item, quantity)
        self._customers.save(customer)
        return self._summarize(customer, restaurant, menu)

    def change_quantity(self, email: str, item_id: str, quantity: int) -> CartSummary:
        customer = self.get_customer(email)
        restaurant, menu = self._ask_catalog(customer.cart)
        customer.cart.change_quantity(item_id, quantity) #warning: lets the user change the quantity of an unavailable item. the user cannot place order with an unavailable item anyway
        self._customers.save(customer)
        return self._summarize(customer, restaurant, menu)

    def remove_from_cart(self, email: str, item_id: str) -> CartSummary:
        customer = self.get_customer(email)
        restaurant, menu = self._ask_catalog(customer.cart)
        customer.cart.remove_item(item_id)
        self._customers.save(customer)
        return self._summarize(customer, restaurant, menu)

    # An empty cart has no prices, so this works without the catalog
    def clear_cart(self, email: str) -> CartSummary:
        customer = self.get_customer(email)
        customer.cart.clear()
        self._customers.save(customer)
        return self._summarize(customer, None, {})

    # The restaurant of the cart and its live menu; an empty cart has none
    def _ask_catalog(self, cart: Cart) -> tuple[RestaurantInfo | None, dict[str, MenuItemInfo]]:
        if cart.restaurant_id is None:
            return None, {}
        restaurant = self._catalog.get_restaurant(cart.restaurant_id, self._clock.now())
        return restaurant, self._catalog.get_menu(cart.restaurant_id)

    def _summarize(
        self, customer: Customer, restaurant: RestaurantInfo | None, menu: dict[str, MenuItemInfo]
    ) -> CartSummary:
        if restaurant is None or customer.cart.is_empty():  # empty now, or its last item was just removed
            return CartSummary(None, [], Money(Decimal(0)))
        fee = self._districts.delivery_fee(restaurant.district, customer.address.district)
        return CartSummary(restaurant, customer.cart.price_lines(menu), fee)
