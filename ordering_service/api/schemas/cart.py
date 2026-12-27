from decimal import Decimal

from pydantic import BaseModel, Field

from domain.order_line import OrderLine


class AddCartItemRequest(BaseModel):
    restaurant_id: str = Field(min_length=1)  # an empty id would be another URL of the catalog
    item_id: str
    quantity: int


class ChangeQuantityRequest(BaseModel):
    quantity: int


class LineResponse(BaseModel):
    item_id: str
    name: str
    price: Decimal
    quantity: int
    line_total: Decimal

    @classmethod
    def of(cls, line: OrderLine) -> "LineResponse":
        return cls(
            item_id=line.item_id,
            name=line.name,
            price=line.price.amount,
            quantity=line.quantity,
            line_total=line.line_total().amount,
        )


class CartResponse(BaseModel):
    restaurant_name: str | None
    lines: list[LineResponse]
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal
