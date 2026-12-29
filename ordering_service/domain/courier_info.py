from dataclasses import dataclass


# GRASP Low Coupling: Ordering's read-only snapshot of an assigned Delivery courier.
@dataclass(frozen=True)
class CourierInfo:
    courier_id: str
    name: str
