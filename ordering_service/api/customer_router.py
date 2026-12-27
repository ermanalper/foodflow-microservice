from fastapi import APIRouter, Depends

from api.schemas.register_customer import CustomerResponse, RegisterCustomerRequest
from dependencies import get_customer_service
from domain.address import Address
from domain.customer import Customer
from domain.services.interfaces.customer_service import CustomerService

router = APIRouter(prefix="/customers", tags=["customers"])


# No try/except here: api/error_handlers.py catches every DomainError and chooses the status code.
@router.post("", status_code=201)
def register(
    request: RegisterCustomerRequest,
    service: CustomerService = Depends(get_customer_service),
) -> CustomerResponse:
    address = Address(request.district, request.street)
    return _to_response(service.register(request.email, request.name, request.surname, address))


@router.get("/{email}")
def get_customer(email: str, service: CustomerService = Depends(get_customer_service)) -> CustomerResponse:
    return _to_response(service.get_customer(email))


def _to_response(customer: Customer) -> CustomerResponse:
    return CustomerResponse(
        email=customer.email,
        name=customer.name,
        surname=customer.surname,
        district=customer.address.district,
        street=customer.address.street,
    )
