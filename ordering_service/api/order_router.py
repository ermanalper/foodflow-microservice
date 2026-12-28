from fastapi import APIRouter, Depends

from api.schemas.cart import LineResponse
from api.schemas.order import OrderResponse
from dependencies import get_order_service
from domain.order import Order
from domain.services.interfaces.order_service import OrderService

router = APIRouter(tags=["orders"])


# No try/except here: api/error_handlers.py catches every DomainError and chooses the status code.
@router.post("/customers/{email}/orders", status_code=201)
def place_order(email: str, service: OrderService = Depends(get_order_service)) -> OrderResponse:
    return _to_response(service.place_order(email))

@router.get("/customers/{email}/orders")
def list_customer_orders(
        email: str,
        service: OrderService = Depends(get_order_service)
) -> list[OrderResponse]:
    orders = service.list_customer_orders(email)
    return [_to_response(order) for order in orders]

def _to_response(order: Order) -> OrderResponse:
    courier = order.courier
    return OrderResponse(
        order_number=order.order_number,
        status=order.status,
        restaurant_name=order.restaurant_name,
        district=order.delivery_address.district,
        street=order.delivery_address.street,
        lines=[LineResponse.of(line) for line in order.lines],
        subtotal=order.subtotal().amount,
        delivery_fee=order.delivery_fee.amount,
        total=order.total().amount,
        payment_method=order.payment_method.display_name(),
        prep_minutes=order.prep_minutes,
        rejection_reason=order.rejection_reason,
        courier_id=None if courier is None else courier.courier_id,
        courier_name=None if courier is None else courier.name,
    )
