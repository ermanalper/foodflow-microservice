from datetime import datetime
from typing import Any

from domain.delivery_job import DeliveryJob


# A job is written in the same way in the courier file and in the queue file
def job_to_dict(job: DeliveryJob) -> dict[str, Any]:
    return {
        "orderNumber": job.order_number,
        "restaurantName": job.restaurant_name,
        "restaurantDistrict": job.restaurant_district,
        "deliveryDistrict": job.delivery_district,
        "deliveryStreet": job.delivery_street,
        "requestedAt": job.requested_at.isoformat(),
    }


def to_job(data: dict[str, Any]) -> DeliveryJob:
    return DeliveryJob(
        order_number=data["orderNumber"],
        restaurant_name=data["restaurantName"],
        restaurant_district=data["restaurantDistrict"],
        delivery_district=data["deliveryDistrict"],
        delivery_street=data["deliveryStreet"],
        requested_at=datetime.fromisoformat(data["requestedAt"]),
    )
