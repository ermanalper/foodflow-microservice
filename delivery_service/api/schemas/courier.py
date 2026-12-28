from pydantic import BaseModel


class CourierLoginRequest(BaseModel):
    courier_id: str
    pin: str


class CourierResponse(BaseModel):
    courier_id: str
    online: bool
    district: str
    active_order_number: int | None
