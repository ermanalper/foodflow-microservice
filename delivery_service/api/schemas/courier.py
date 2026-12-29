from pydantic import BaseModel


class CourierLoginRequest(BaseModel):
    courier_id: str
    pin: str


class CourierResponse(BaseModel):
    courier_id: str
    online: bool
    district: str
    active_order_number: int | None

class JobResponse(BaseModel):
    order_number: int
    order_status: str
    restaurant_name: str
    delivery_district: str
    delivery_street: str