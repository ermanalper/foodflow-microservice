from decimal import Decimal

from pydantic import BaseModel


class RestaurantResponse(BaseModel):
    id: str
    name: str
    cuisine: str
    district: str
    min_basket: Decimal
    is_open: bool
