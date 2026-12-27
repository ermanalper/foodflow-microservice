from fastapi import APIRouter, Depends

from api.schemas.cart import AddCartItemRequest, CartResponse, ChangeQuantityRequest, LineResponse
from api.schemas.register_customer import CustomerResponse, RegisterCustomerRequest
from dependencies import get_customer_service
from domain.address import Address
from domain.cart_summary import CartSummary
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


@router.get("/{email}/cart")
def view_cart(email: str, service: CustomerService = Depends(get_customer_service)) -> CartResponse:
    return _to_cart_response(service.view_cart(email))


@router.post("/{email}/cart/items")
def add_to_cart(
    email: str,
    request: AddCartItemRequest,
    service: CustomerService = Depends(get_customer_service),
) -> CartResponse:
    return _to_cart_response(
        service.add_to_cart(email, request.restaurant_id, request.item_id, request.quantity)
    )


@router.patch("/{email}/cart/items/{item_id}")
def change_quantity(
    email: str,
    item_id: str,
    request: ChangeQuantityRequest,
    service: CustomerService = Depends(get_customer_service),
) -> CartResponse:
    return _to_cart_response(service.change_quantity(email, item_id, request.quantity))


@router.delete("/{email}/cart/items/{item_id}")
def remove_from_cart(
    email: str, item_id: str, service: CustomerService = Depends(get_customer_service)
) -> CartResponse:
    return _to_cart_response(service.remove_from_cart(email, item_id))


@router.delete("/{email}/cart")
def clear_cart(email: str, service: CustomerService = Depends(get_customer_service)) -> CartResponse:
    return _to_cart_response(service.clear_cart(email))


def _to_response(customer: Customer) -> CustomerResponse:
    return CustomerResponse(
        email=customer.email,
        name=customer.name,
        surname=customer.surname,
        district=customer.address.district,
        street=customer.address.street,
    )


def _to_cart_response(cart: CartSummary) -> CartResponse:
    return CartResponse(
        restaurant_name=None if cart.restaurant is None else cart.restaurant.name,
        lines=[
            LineResponse(
                item_id=line.item_id,
                name=line.name,
                price=line.price.amount,
                quantity=line.quantity,
                line_total=line.line_total().amount,
            )
            for line in cart.lines
        ],
        subtotal=cart.subtotal().amount,
        delivery_fee=cart.delivery_fee.amount,
        total=cart.total().amount,
    )
