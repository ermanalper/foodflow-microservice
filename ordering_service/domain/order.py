from decimal import Decimal

from domain.address import Address
from domain.money import Money
from domain.order_line import OrderLine
from domain.order_status import OrderStatus
from domain.payment_method import PaymentMethod
from domain.restaurant_info import RestaurantInfo


class Order:
    def __init__(
        self,
        order_number: int,
        customer_email: str,
        delivery_address: Address,
        restaurant: RestaurantInfo,
        lines: list[OrderLine],
        delivery_fee: Money,
        payment_method: PaymentMethod,
    ) -> None:
        self._order_number = order_number
        self._customer_email = customer_email
        self._delivery_address = delivery_address
        self._restaurant_id = restaurant.id
        self._restaurant_name = restaurant.name
        self._restaurant_district = restaurant.district
        self._lines = list(lines)
        self._delivery_fee = delivery_fee
        self._payment_method = payment_method
        self._status = OrderStatus.PLACED

    @property
    def order_number(self) -> int:
        return self._order_number

    @property
    def customer_email(self) -> str:
        return self._customer_email

    @property
    def delivery_address(self) -> Address:
        return self._delivery_address

    @property
    def restaurant_id(self) -> str:
        return self._restaurant_id

    @property
    def restaurant_name(self) -> str:
        return self._restaurant_name

    @property
    def restaurant_district(self) -> str:
        return self._restaurant_district

    @property
    def lines(self) -> list[OrderLine]:
        return list(self._lines)

    @property
    def delivery_fee(self) -> Money:
        return self._delivery_fee

    @property
    def payment_method(self) -> PaymentMethod:
        return self._payment_method

    @property
    def status(self) -> OrderStatus:
        return self._status

    def subtotal(self) -> Money:
        return sum((line.line_total() for line in self._lines), Money(Decimal(0)))

    def total(self) -> Money:
        return self.subtotal() + self._delivery_fee
