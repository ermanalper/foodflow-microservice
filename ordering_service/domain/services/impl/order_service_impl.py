from domain.clients.catalog_client import CatalogClient
from domain.clock import Clock
from domain.district_map import DistrictMap
from domain.errors import CustomerNotFoundError, EmptyCartError
from domain.order import Order
from domain.repositories.customer_repository import CustomerRepository
from domain.repositories.order_repository import OrderRepository
from domain.services.interfaces.order_service import OrderService


class OrderServiceImpl(OrderService):
    def __init__(
        self,
        customers: CustomerRepository,
        orders: OrderRepository,
        catalog: CatalogClient,
        districts: DistrictMap,
        clock: Clock,
    ) -> None:
        self._customers = customers
        self._orders = orders
        self._catalog = catalog
        self._districts = districts
        self._clock = clock

    # The catalog is asked first, so nothing is changed if it does not answer
    def place_order(self, email: str) -> Order:
        customer = self._customers.get(email)
        if customer is None:
            raise CustomerNotFoundError(f"Customer with email: {email} is not found")
        restaurant_id = customer.cart.restaurant_id
        if restaurant_id is None:  # an empty cart has no restaurant to ask about (BR-4)
            raise EmptyCartError("Your cart is empty.")
        restaurant = self._catalog.get_restaurant(restaurant_id, self._clock.now())
        menu = self._catalog.get_menu(restaurant_id)
        order = customer.place_order(self._orders.next_order_number(), restaurant, menu, self._districts)
        # the order is saved first: if that fails, the customer still has the cart
        self._orders.save(order)
        self._customers.save(customer)
        return order
    def list_customer_orders(self, email: str) -> list[Order]:
        customer = self._customers.get(email)

        if customer is None:
            raise CustomerNotFoundError(
                f"Customer with email: {email} is not found"
            )

        return self._orders.list_by_customer(email)