from fastapi import APIRouter, Depends

from api.schemas.assignment import AssignmentRequest, AssignmentResponse
from api.schemas.courier import CourierLoginRequest, CourierResponse, JobResponse
from dependencies import get_courier_service
from domain.courier import Courier
from domain.services.interfaces.courier_service import CourierService

router = APIRouter(tags=["couriers"])


# No try/except here: api/error_handlers.py catches every DomainError and chooses the status code.
@router.post("/couriers/login")
def login(request: CourierLoginRequest, service: CourierService = Depends(get_courier_service)) -> CourierResponse:
    return _to_response(service.login(request.courier_id, request.pin))


@router.post("/couriers/{courier_id}/online")
def go_online(courier_id: str, service: CourierService = Depends(get_courier_service)) -> CourierResponse:
    return _to_response(service.go_online(courier_id))


@router.post("/couriers/{courier_id}/offline")
def go_offline(courier_id: str, service: CourierService = Depends(get_courier_service)) -> CourierResponse:
    return _to_response(service.go_offline(courier_id))


@router.post("/couriers/{courier_id}/pickup/{order_number}")
def pick_up(
    courier_id: str, order_number: int, service: CourierService = Depends(get_courier_service)
) -> CourierResponse:
    return _to_response(service.pick_up(courier_id, order_number))


@router.post("/couriers/{courier_id}/deliver/{order_number}")
def deliver(
    courier_id: str, order_number: int, service: CourierService = Depends(get_courier_service)
) -> CourierResponse:
    return _to_response(service.deliver(courier_id, order_number))


# Called only by Ordering, when an owner accepts an order
@router.post("/assignments")
def assign(request: AssignmentRequest, service: CourierService = Depends(get_courier_service)) -> AssignmentResponse:
    courier = service.assign(
        order_number=request.order_number,
        restaurant_name=request.restaurant_name,
        restaurant_district=request.restaurant_district,
        delivery_district=request.delivery_district,
        delivery_street=request.delivery_street,
    )
    if courier is None:
        return AssignmentResponse(courier_id=None, courier_name=None)
    return AssignmentResponse(courier_id=courier.id, courier_name=courier.name)

@router.get("/couriers/{courier_id}/job")
def view_job(
        courier_id: str,
        service: CourierService = Depends(get_courier_service)
) -> JobResponse | None:
    current = service.view_job(courier_id)

    if current is None:
        return None

    return JobResponse(
        order_number=current.job.order_number,
        order_status=current.order_status,
        restaurant_name=current.job.restaurant_name,
        delivery_district=current.job.delivery_district,
        delivery_street=current.job.delivery_street,
    )

def _to_response(courier: Courier) -> CourierResponse:
    return CourierResponse(
        courier_id=courier.id,
        online=courier.online,
        district=courier.current_district,
        active_order_number=None if courier.active_job is None else courier.active_job.order_number,
    )
