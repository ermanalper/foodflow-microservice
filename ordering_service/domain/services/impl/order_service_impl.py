from domain.clients.catalog_client import CatalogClient
from domain.clock import Clock
from domain.courier_info import CourierInfo
from domain.district_map import DistrictMap
from domain.errors import CustomerNotFoundError, EmptyCartError
from domain.order import Order
from domain.repositories.customer_repository import CustomerRepository
from domain.repositories.order_repository import OrderRepository
from domain.services.interfaces.order_service import OrderService
from domain.clients.delivery_client import DeliveryClient
from domain.errors import OrderNotFoundError
from domain.order_status import OrderStatus

# GRASP Controller (UC6, UC9, UC10, UC13, UC14); SOLID DIP: depends on repository and client interfaces.
class OrderServiceImpl(OrderService):
    def __init__(
        self,
        customers: CustomerRepository,
        orders: OrderRepository,
        catalog: CatalogClient,
        delivery: DeliveryClient,
        districts: DistrictMap,
        clock: Clock,
    ) -> None:
        self._customers = customers
        self._orders = orders
        self._catalog = catalog
        self._delivery = delivery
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

    def require_own_order(
            self, restaurant_id: str, order_number: int
    ) -> Order:
        order = self._orders.get(order_number)

        if order is None or order.restaurant_id != restaurant_id:
            raise OrderNotFoundError(
                f"Order {order_number} is not found."
            )

        return order

    def accept(
            self, restaurant_id: str, order_number: int, prep_minutes: int
    ) -> Order:
        order = self.require_own_order(restaurant_id, order_number)

        order.accept(prep_minutes, self._clock.now())

        courier = self._delivery.request_courier(order)

        if courier is not None:
            order.assign_courier(courier)

        self._orders.save(order)

        return order

    def reject(
            self, restaurant_id: str, order_number: int, reason: str
    ) -> Order:
        order = self.require_own_order(restaurant_id, order_number)

        order.reject(reason)
        self._orders.save(order)

        return order

    def mark_ready(
            self, restaurant_id: str, order_number: int
    ) -> Order:
        order = self.require_own_order(restaurant_id, order_number)

        order.mark_ready()
        self._orders.save(order)

        return order

    def cancel(self, email: str, order_number: int) -> Order:
        order = self._orders.get(order_number)

        if order is None or order.customer_email != email:
            raise OrderNotFoundError(
                f"Order {order_number} is not found."
            )

        order.cancel()
        self._orders.save(order)

        return order

    def list_restaurant_orders(
            self, restaurant_id: str, status: OrderStatus | None = None
    ) -> list[Order]:

        orders = self._orders.list_by_restaurant(restaurant_id)

        if status is not None:
            return [order for order in orders if order.status == status]

        return [order for order in orders if order.is_open()]

    # Called by Delivery when a waiting order gets its courier
    def assign_courier(
            self, order_number: int, courier: CourierInfo
    ) -> Order:
        order = self._get_order(order_number)

        order.assign_courier(courier)
        self._orders.save(order)

        return order

    # pick_up and deliver: Delivery has already checked the courier (BR-16)
    def pick_up(self, order_number: int) -> Order:
        order = self._get_order(order_number)

        order.pick_up()
        self._orders.save(order)

        return order

    def deliver(self, order_number: int) -> Order:
        order = self._get_order(order_number)

        order.deliver()
        self._orders.save(order)

        return order

    def _get_order(self, order_number: int) -> Order:
        order = self._orders.get(order_number)

        if order is None:
            raise OrderNotFoundError(
                f"Order {order_number} is not found."
            )

        return order

    def get_order(self, order_number: int) -> Order:
        return self._get_order(order_number)