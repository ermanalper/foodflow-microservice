from fastapi import APIRouter, Depends

from api.schemas.restaurant_schema import RestaurantResponse
from dependencies import get_restaurant_service
from domain.restaurant import Restaurant
from domain.services.interfaces.restaurant_service import RestaurantService

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


@router.get("")
def list_restaurants(
    cuisine: str | None = None,
    district: str | None = None,
    service: RestaurantService = Depends(get_restaurant_service),
) -> list[RestaurantResponse]:
    return [_to_response(r, service.is_open(r.id, None)) for r in service.find_restaurants(cuisine, district)]


def _to_response(restaurant: Restaurant, is_open: bool) -> RestaurantResponse:
    return RestaurantResponse(
        id=restaurant.id,
        name=restaurant.name,
        cuisine=restaurant.cuisine,
        district=restaurant.district,
        min_basket=restaurant.min_basket.amount,
        is_open=is_open,
    )
