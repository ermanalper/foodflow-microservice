import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from threading import Lock
from typing import Any

from domain.address import Address
from domain.cash_payment import CashPayment
from domain.courier_info import CourierInfo
from domain.errors import DomainError, PersistenceError
from domain.money import Money
from domain.order import Order
from domain.order_line import OrderLine
from domain.order_status import OrderStatus
from domain.payment_method import PaymentMethod
from domain.repositories.order_repository import OrderRepository
from domain.restaurant_info import RestaurantInfo

FIRST_ORDER_NUMBER = 1001
PAYMENT_METHODS: dict[str, PaymentMethod] = {method.display_name(): method for method in [CashPayment()]}


# GRASP Pure Fabrication & SOLID DIP: implements OrderRepository with hand-written JSON mapping.
# Reads the file on every call, so an order that was changed but not saved is simply lost.
class JsonOrderRepository(OrderRepository):
    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = Lock()  # FastAPI runs requests in separate threads
        self._last_number = max(self._read(), default=FIRST_ORDER_NUMBER - 1)  # damaged file stops the service at start

    # BR-6: a number is given only once, also to two orders at the same time. A refused order leaves a gap.
    def next_order_number(self) -> int:
        with self._lock:
            self._last_number += 1
            return self._last_number

    def get(self, order_number: int) -> Order | None:
        with self._lock:
            return self._read().get(order_number)

    def list_by_customer(self, email: str) -> list[Order]:
        with self._lock:
            return [order for order in self._read().values() if order.customer_email == email]

    def list_by_restaurant(self, restaurant_id: str) -> list[Order]:
        with self._lock:
            return [order for order in self._read().values() if order.restaurant_id == restaurant_id]

    def save(self, order: Order) -> None:
        with self._lock:
            orders = self._read()
            orders[order.order_number] = order
            self._write(orders)

    def _read(self) -> dict[int, Order]:
        try:
            text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}  # BR-18: missing state means "nothing yet"
        except (OSError, UnicodeDecodeError) as error:
            raise PersistenceError(f"Cannot read {self._path}: {error}") from error
        try:
            orders = [self._to_order(data) for data in json.loads(text)["orders"]]
        # ArithmeticError: Decimal refuses text that is not a number
        except (KeyError, TypeError, ValueError, ArithmeticError, DomainError) as error:
            raise PersistenceError(f"The order file {self._path} is damaged: {error!r}") from error
        by_number = {order.order_number: order for order in orders}
        if len(by_number) != len(orders):
            raise PersistenceError(f"The order file {self._path} is damaged: an order number appears twice")
        return by_number

    def _write(self, orders: dict[int, Order]) -> None:
        content = {"orders": [self._to_dict(order) for order in orders.values()]}
        # a temporary file is written first, so a failed write never leaves a half-written file
        temp = self._path.with_name(self._path.name + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
            temp.replace(self._path)
        except OSError as error:
            raise PersistenceError(f"Cannot write {self._path}: {error}") from error

    # Amounts are written as text, because a JSON number would pass through float
    def _to_dict(self, order: Order) -> dict[str, Any]:
        courier = order.courier
        return {
            "orderNumber": order.order_number,
            "customerEmail": order.customer_email,
            "deliveryAddress": {"district": order.delivery_address.district, "street": order.delivery_address.street},
            "restaurant": {
                "id": order.restaurant_id,
                "name": order.restaurant_name,
                "district": order.restaurant_district,
            },
            "lines": [
                {
                    "itemId": line.item_id,
                    "name": line.name,
                    "price": str(line.price.amount),
                    "quantity": line.quantity,
                }
                for line in order.lines
            ],
            "deliveryFee": str(order.delivery_fee.amount),
            "paymentMethod": order.payment_method.display_name(),
            "status": order.status.value,
            "acceptedAt": None if order.accepted_at is None else order.accepted_at.isoformat(),
            "prepMinutes": order.prep_minutes,
            "rejectionReason": order.rejection_reason,
            "courier": None if courier is None else {"id": courier.courier_id, "name": courier.name},
        }

    def _to_order(self, data: dict[str, Any]) -> Order:
        address = data["deliveryAddress"]
        restaurant = data["restaurant"]
        accepted_at = data["acceptedAt"]
        courier = data["courier"]
        return Order(
            order_number=int(data["orderNumber"]),
            customer_email=data["customerEmail"],
            delivery_address=Address(address["district"], address["street"]),
            # an order keeps only the id, name and district; the other two are not in the file
            restaurant=RestaurantInfo(
                restaurant["id"], restaurant["name"], restaurant["district"], min_basket=Money(Decimal(0)), is_open=True
            ),
            lines=[
                OrderLine(line["itemId"], line["name"], Money(Decimal(line["price"])), int(line["quantity"]))
                for line in data["lines"]
            ],
            delivery_fee=Money(Decimal(data["deliveryFee"])),
            payment_method=PAYMENT_METHODS[data["paymentMethod"]],
            status=OrderStatus(data["status"]),
            accepted_at=None if accepted_at is None else datetime.fromisoformat(accepted_at),
            prep_minutes=data["prepMinutes"],
            rejection_reason=data["rejectionReason"],
            courier=None if courier is None else CourierInfo(courier["id"], courier["name"]),
        )
