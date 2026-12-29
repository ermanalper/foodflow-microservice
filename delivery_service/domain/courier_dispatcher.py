from domain.courier import Courier
from domain.delivery_job import DeliveryJob
from domain.district_map import DistrictMap


# GRASP Pure Fabrication: selects the nearest free online courier with lowest-id tie-break (BR-15).
class CourierDispatcher:
    def __init__(self, districts: DistrictMap) -> None:
        self._districts = districts

    # BR-15: the nearest to the restaurant; if two are equally near, the lowest id
    def nearest_free(self, job: DeliveryJob, couriers: list[Courier]) -> Courier | None:
        return min(
            (courier for courier in couriers if courier.is_free()),
            key=lambda courier: (
                self._districts.distance_km(courier.current_district, job.restaurant_district),
                courier.id,
            ),
            default=None,
        )
