from dataclasses import dataclass
from datetime import datetime


# What the courier needs to know about an order; the order itself belongs to the ordering service
@dataclass(frozen=True)
class DeliveryJob:
    order_number: int
    restaurant_name: str
    restaurant_district: str
    delivery_district: str
    delivery_street: str
    requested_at: datetime
