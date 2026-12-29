from datetime import datetime
from decimal import Decimal

from domain.address import Address
from domain.courier_info import CourierInfo
from domain.money import Money
from domain.order_line import OrderLine
from domain.order_status import OrderStatus
from domain.payment_method import PaymentMethod
from domain.restaurant_info import RestaurantInfo
from domain.errors import (
    InvalidPrepTimeError,
    MissingRejectionReasonError,
    InvalidStatusTransitionError,
)

# GRASP Information Expert: owns every order status transition (BR-13, BR-14) and price snapshot (BR-7).
class Order:
    # the parameters after payment_method are for restoring a saved order
    def __init__(
        self,
        order_number: int,
        customer_email: str,
        delivery_address: Address,
        restaurant: RestaurantInfo,
        lines: list[OrderLine],
        delivery_fee: Money,
        payment_method: PaymentMethod,
        status: OrderStatus = OrderStatus.PLACED,
        accepted_at: datetime | None = None,
        prep_minutes: int | None = None,
        rejection_reason: str | None = None,
        courier: CourierInfo | None = None,
    ) -> None:
        if not lines:
            raise ValueError("An order has at least one line")
        self._order_number = order_number
        self._customer_email = customer_email
        self._delivery_address = delivery_address
        self._restaurant_id = restaurant.id
        self._restaurant_name = restaurant.name
        self._restaurant_district = restaurant.district
        self._lines = list(lines)
        self._delivery_fee = delivery_fee
        self._payment_method = payment_method
        self._status = status
        self._accepted_at = accepted_at
        self._prep_minutes = prep_minutes
        self._rejection_reason = rejection_reason
        self._courier = courier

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

    @property
    def accepted_at(self) -> datetime | None:
        return self._accepted_at

    @property
    def prep_minutes(self) -> int | None:
        return self._prep_minutes

    @property
    def rejection_reason(self) -> str | None:
        return self._rejection_reason

    @property
    def courier(self) -> CourierInfo | None:
        return self._courier

    def subtotal(self) -> Money:
        return sum((line.line_total() for line in self._lines), Money(Decimal(0)))

    def total(self) -> Money:
        return self.subtotal() + self._delivery_fee

    def accept(self, prep_minutes: int, at: datetime) -> None:
        if not 5 <= prep_minutes <= 90:
            raise InvalidPrepTimeError(
                "Preparation time must be between 5 and 90 minutes."
            )

        self._change_status(OrderStatus.ACCEPTED)
        self._prep_minutes = prep_minutes
        self._accepted_at = at

    def reject(self, reason: str) -> None:
        if not reason.strip():
            raise MissingRejectionReasonError(
                "Rejection reason is required."
            )

        self._change_status(OrderStatus.REJECTED)
        self._rejection_reason = reason.strip()

    def mark_ready(self) -> None:
        self._change_status(OrderStatus.READY)

    def pick_up(self) -> None:
        self._change_status(OrderStatus.PICKED_UP)

    def deliver(self) -> None:
        self._change_status(OrderStatus.DELIVERED)

    def cancel(self) -> None:
        self._change_status(OrderStatus.CANCELLED)

    def assign_courier(self, courier: CourierInfo) -> None:
        if self._status not in (
                OrderStatus.ACCEPTED, OrderStatus.READY
        ):
            raise InvalidStatusTransitionError(
                "A courier cannot be assigned to this order."
            )

        self._courier = courier

    def is_open(self) -> bool:
        return self._status in (
            OrderStatus.PLACED,
            OrderStatus.ACCEPTED,
            OrderStatus.READY,
            OrderStatus.PICKED_UP,
        )

    def _change_status(self, new_status: OrderStatus) -> None:
        allowed = {
            OrderStatus.PLACED: {
                OrderStatus.ACCEPTED,
                OrderStatus.REJECTED,
                OrderStatus.CANCELLED,
            },
            OrderStatus.ACCEPTED: {OrderStatus.READY},
            OrderStatus.READY: {OrderStatus.PICKED_UP},
            OrderStatus.PICKED_UP: {OrderStatus.DELIVERED},
        }

        if new_status not in allowed.get(self._status, set()):
            raise InvalidStatusTransitionError(
                f"Cannot change order status from "
                f"{self._status.value} to {new_status.value}."
            )

        self._status = new_status