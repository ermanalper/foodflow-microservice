from decimal import Decimal

from pydantic import BaseModel

from api.schemas.cart import LineResponse
from domain.order_status import OrderStatus


class OrderResponse(BaseModel):
    order_number: int
    status: OrderStatus
    restaurant_name: str
    district: str
    street: str
    lines: list[LineResponse]
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal
    payment_method: str
    prep_minutes: int | None
    rejection_reason: str | None
    courier_id: str | None
    courier_name: str | None

class AcceptOrderRequest(BaseModel):
    restaurant_id: str
    prep_minutes: int


class RejectOrderRequest(BaseModel):
    restaurant_id: str
    reason: str


class MarkReadyRequest(BaseModel):
    restaurant_id: str


class CancelOrderRequest(BaseModel):
    email: str


class AssignCourierRequest(BaseModel):
    courier_id: str
    courier_name: str
