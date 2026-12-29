from fastapi import APIRouter, Depends

from api.schemas.cart import LineResponse
from api.schemas.order import (
    OrderResponse,
    AcceptOrderRequest,
    RejectOrderRequest,
    MarkReadyRequest,
    CancelOrderRequest,
    AssignCourierRequest,
)
from dependencies import get_order_service
from domain.courier_info import CourierInfo
from domain.order import Order
from domain.services.interfaces.order_service import OrderService
from domain.order_status import OrderStatus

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

@router.get("/orders/{order_number}")
def get_order(
        order_number: int,
        service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    return _to_response(service.get_order(order_number))

@router.post("/orders/{order_number}/accept")
def accept_order(
        order_number: int,
        request: AcceptOrderRequest,
        service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    order = service.accept(
        request.restaurant_id,
        order_number,
        request.prep_minutes
    )
    return _to_response(order)


@router.post("/orders/{order_number}/reject")
def reject_order(
        order_number: int,
        request: RejectOrderRequest,
        service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    order = service.reject(
        request.restaurant_id,
        order_number,
        request.reason
    )
    return _to_response(order)


@router.post("/orders/{order_number}/ready")
def mark_ready(
        order_number: int,
        request: MarkReadyRequest,
        service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    order = service.mark_ready(
        request.restaurant_id,
        order_number
    )
    return _to_response(order)


@router.post("/orders/{order_number}/cancel")
def cancel_order(
        order_number: int,
        request: CancelOrderRequest,
        service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    order = service.cancel(
        request.email,
        order_number
    )
    return _to_response(order)


# The next three are called only by Delivery. This one: a waiting order gets a courier
@router.post("/orders/{order_number}/courier")
def assign_courier(
        order_number: int,
        request: AssignCourierRequest,
        service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    order = service.assign_courier(
        order_number,
        CourierInfo(request.courier_id, request.courier_name)
    )
    return _to_response(order)


@router.post("/orders/{order_number}/picked-up")
def pick_up(
        order_number: int,
        service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    return _to_response(service.pick_up(order_number))


@router.post("/orders/{order_number}/delivered")
def deliver(
        order_number: int,
        service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    return _to_response(service.deliver(order_number))


@router.get("/restaurants/{restaurant_id}/orders")
def list_restaurant_orders(
        restaurant_id: str,
        status: OrderStatus | None = None,
        service: OrderService = Depends(get_order_service)
) -> list[OrderResponse]:
    orders = service.list_restaurant_orders(
        restaurant_id, status
    )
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
