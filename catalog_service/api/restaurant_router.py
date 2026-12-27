from datetime import datetime

from fastapi import APIRouter, Depends

from api.schemas.restaurant_schema import (
    AddMenuItemRequest,
    MenuItemResponse,
    OpenResponse,
    OwnerLoginRequest,
    OwnerLoginResponse,
    RestaurantResponse,
    UpdateMenuItemRequest,
)
from dependencies import get_restaurant_service
from domain.menu_item import MenuItem
from domain.money import Money
from domain.restaurant import Restaurant
from domain.services.interfaces.restaurant_service import RestaurantService


router = APIRouter(tags=["restaurants"])


# No try/except here: api/error_handlers.py catches every DomainError and chooses the status code.
@router.get("/restaurants")
def list_restaurants(
    cuisine: str | None = None,
    district: str | None = None,
    service: RestaurantService = Depends(get_restaurant_service),
) -> list[RestaurantResponse]:
    return [_to_response(r, service.is_open(r.id, None)) for r in service.find_restaurants(cuisine, district)]



@router.get("/restaurants/{restaurant_id}")
def get_restaurant(
    restaurant_id: str, service: RestaurantService = Depends(get_restaurant_service)
) -> RestaurantResponse:
    return _to_response(service.get_restaurant(restaurant_id), service.is_open(restaurant_id, None))


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str, service: RestaurantService = Depends(get_restaurant_service)
) -> list[MenuItemResponse]:
    return [_to_item_response(item) for item in service.get_restaurant(restaurant_id).menu.values()]



@router.get("/restaurants/{restaurant_id}/open")
def get_open(
    restaurant_id: str,
    at: datetime | None = None,
    service: RestaurantService = Depends(get_restaurant_service),
) -> OpenResponse:
    return OpenResponse(is_open=service.is_open(restaurant_id, at))



@router.post("/owners/login")
def login_owner(
    request: OwnerLoginRequest,
    service: RestaurantService = Depends(get_restaurant_service),
) -> OwnerLoginResponse:
    return OwnerLoginResponse(restaurant_id=service.login_owner(request.restaurant_id, request.pin))




@router.post("/restaurants/{restaurant_id}/menu", status_code=201)
def add_menu_item(
    restaurant_id: str,
    request: AddMenuItemRequest,
    service: RestaurantService = Depends(get_restaurant_service),
) -> MenuItemResponse:
    item = service.add_menu_item(restaurant_id, request.name, request.category, Money(request.price))
    return _to_item_response(item)



@router.patch("/restaurants/{restaurant_id}/menu/{item_id}")
def update_menu_item(
    restaurant_id: str,
    item_id: str,
    request: UpdateMenuItemRequest,
    service: RestaurantService = Depends(get_restaurant_service),
) -> MenuItemResponse:
    price = None if request.price is None else Money(request.price)
    item = service.update_menu_item(restaurant_id, item_id, price, request.available)
    return _to_item_response(item)



def _to_response(restaurant: Restaurant, is_open: bool) -> RestaurantResponse:
    return RestaurantResponse(
        id=restaurant.id,
        name=restaurant.name,
        cuisine=restaurant.cuisine,
        district=restaurant.district,
        min_basket=restaurant.min_basket.amount,
        is_open=is_open,
    )


def _to_item_response(item: MenuItem) -> MenuItemResponse:
    return MenuItemResponse(
        id=item.id,
        name=item.name,
        category=item.category,
        price=item.price.amount,
        available=item.available,
    )
