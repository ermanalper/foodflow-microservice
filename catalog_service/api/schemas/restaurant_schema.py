from decimal import Decimal

from pydantic import BaseModel


class RestaurantResponse(BaseModel):
    id: str
    name: str
    cuisine: str
    district: str
    min_basket: Decimal
    is_open: bool


class OpenResponse(BaseModel):
    is_open: bool


class MenuItemResponse(BaseModel):
    id: str
    name: str
    category: str
    price: Decimal
    available: bool
