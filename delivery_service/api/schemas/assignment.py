from pydantic import BaseModel


class AssignmentRequest(BaseModel):
    order_number: int
    restaurant_name: str
    restaurant_district: str
    delivery_district: str
    delivery_street: str


# Both fields are null if the order waits for a courier
class AssignmentResponse(BaseModel):
    courier_id: str | None
    courier_name: str | None
