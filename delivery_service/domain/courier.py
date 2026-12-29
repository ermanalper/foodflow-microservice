from domain.delivery_job import DeliveryJob
from domain.errors import CourierHasActiveJobError, NotAssignedCourierError


# GRASP Information Expert: enforces one active job, offline rules (BR-16), and district updates (BR-15).
class Courier:
    def __init__(
        self,
        id: str,
        name: str,
        pin: str,
        current_district: str,
        online: bool = False,
        active_job: DeliveryJob | None = None,
    ) -> None:
        self._id = id
        self._name = name
        self._pin = pin
        self._current_district = current_district
        self._online = online
        self._active_job = active_job

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def pin(self) -> str:
        return self._pin

    @property
    def current_district(self) -> str:
        return self._current_district

    @property
    def online(self) -> bool:
        return self._online

    @property
    def active_job(self) -> DeliveryJob | None:
        return self._active_job

    def matches_pin(self, pin: str) -> bool:
        return self._pin == pin

    def is_free(self) -> bool:
        return self._online and self._active_job is None

    def go_online(self) -> None:
        self._online = True

    def go_offline(self) -> None:
        if self._active_job is not None:  # BR-16
            raise CourierHasActiveJobError(
                f"You cannot go offline before you deliver order {self._active_job.order_number}."
            )
        self._online = False

    def assign(self, job: DeliveryJob) -> None:
        if self._active_job is not None:  # BR-16
            raise CourierHasActiveJobError(f"Courier {self._id} already has order {self._active_job.order_number}.")
        self._active_job = job

    def check_has_job(self, order_number: int) -> None:
        if self._active_job is None or self._active_job.order_number != order_number:  # BR-16
            raise NotAssignedCourierError(f"Order {order_number} is not assigned to you.")

    # BR-15: the courier is now where the order was delivered
    def complete_delivery(self) -> None:
        if self._active_job is None:
            raise ValueError("There is no job to complete")
        self._current_district = self._active_job.delivery_district
        self._active_job = None
