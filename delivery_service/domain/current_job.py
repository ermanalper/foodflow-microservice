from dataclasses import dataclass

from domain.delivery_job import DeliveryJob


@dataclass(frozen=True)
class CurrentJob:
    job: DeliveryJob
    order_status: str