from datetime import datetime

from fastapi import APIRouter, Depends

from api.schemas.restaurant_schema import MenuItemResponse, OpenResponse, RestaurantResponse
from dependencies import get_restaurant_service
from domain.menu_item import MenuItem
from domain.restaurant import Restaurant
from domain.services.interfaces.restaurant_service import RestaurantService

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


# No try/except here: api/error_handlers.py catches every DomainError and chooses the status code.
@router.get("")
def list_restaurants(
    cuisine: str | None = None,
    district: str | None = None,
    service: RestaurantService = Depends(get_restaurant_service),
) -> list[RestaurantResponse]:
    return [_to_response(r, service.is_open(r.id, None)) for r in service.find_restaurants(cuisine, district)]


@router.get("/{restaurant_id}")
def get_restaurant(
    restaurant_id: str, service: RestaurantService = Depends(get_restaurant_service)
) -> RestaurantResponse:
    return _to_response(service.get_restaurant(restaurant_id), service.is_open(restaurant_id, None))


@router.get("/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str, service: RestaurantService = Depends(get_restaurant_service)
) -> list[MenuItemResponse]:
    return [_to_item_response(item) for item in service.get_restaurant(restaurant_id).menu.values()]


@router.get("/{restaurant_id}/open")
def get_open(
    restaurant_id: str,
    at: datetime | None = None,
    service: RestaurantService = Depends(get_restaurant_service),
) -> OpenResponse:
    return OpenResponse(is_open=service.is_open(restaurant_id, at))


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
