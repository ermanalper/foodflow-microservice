from decimal import Decimal

from pydantic import BaseModel, Field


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


class OwnerLoginRequest(BaseModel):
    restaurant_id: str
    pin: str


class OwnerLoginResponse(BaseModel):
    restaurant_id: str


class AddMenuItemRequest(BaseModel):
    name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    price: Decimal

    
class UpdateMenuItemRequest(BaseModel):
    price: Decimal | None = None
    available: bool | None = None
