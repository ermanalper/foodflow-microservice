from dataclasses import dataclass


@dataclass(frozen=True)
class CourierInfo:
    courier_id: str
    name: str
