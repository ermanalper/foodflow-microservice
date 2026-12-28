from fastapi import APIRouter, Depends

from api.schemas.courier import CourierLoginRequest, CourierResponse
from dependencies import get_courier_service
from domain.courier import Courier
from domain.services.interfaces.courier_service import CourierService

router = APIRouter(prefix="/couriers", tags=["couriers"])


# No try/except here: api/error_handlers.py catches every DomainError and chooses the status code.
@router.post("/login")
def login(request: CourierLoginRequest, service: CourierService = Depends(get_courier_service)) -> CourierResponse:
    return _to_response(service.login(request.courier_id, request.pin))


@router.post("/{courier_id}/online")
def go_online(courier_id: str, service: CourierService = Depends(get_courier_service)) -> CourierResponse:
    return _to_response(service.go_online(courier_id))


@router.post("/{courier_id}/offline")
def go_offline(courier_id: str, service: CourierService = Depends(get_courier_service)) -> CourierResponse:
    return _to_response(service.go_offline(courier_id))


def _to_response(courier: Courier) -> CourierResponse:
    return CourierResponse(
        courier_id=courier.id,
        online=courier.online,
        district=courier.current_district,
        active_order_number=None if courier.active_job is None else courier.active_job.order_number,
    )
