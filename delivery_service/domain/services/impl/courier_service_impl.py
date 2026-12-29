from threading import Lock

from domain.clients.ordering_client import OrderingClient
from domain.clock import Clock
from domain.courier import Courier
from domain.courier_dispatcher import CourierDispatcher
from domain.delivery_job import DeliveryJob
from domain.errors import (
    CourierNotFoundError,
    InvalidCredentialsError,
    OrderStatusError,
    ServiceUnavailableError,
)
from domain.repositories.courier_repository import CourierRepository
from domain.repositories.job_queue_repository import JobQueueRepository
from domain.services.interfaces.courier_service import CourierService
from domain.current_job import CurrentJob

# GRASP Controller (UC11, UC12, UC15); SOLID DIP: depends on repository, OrderingClient, and Clock interfaces.
class CourierServiceImpl(CourierService):
    def __init__(
        self,
        couriers: CourierRepository,
        queue: JobQueueRepository,
        dispatcher: CourierDispatcher,
        ordering: OrderingClient,
        clock: Clock,
    ) -> None:
        self._couriers = couriers
        self._queue = queue
        self._dispatcher = dispatcher
        self._ordering = ordering
        self._clock = clock
        # Two requests at the same time must not give two orders to one courier (BR-16)
        self._lock = Lock()

    # The same message for a wrong id and a wrong PIN, so nobody can find out which ids exist
    def login(self, courier_id: str, pin: str) -> Courier:
        courier = self._couriers.get(courier_id)
        if courier is None or not courier.matches_pin(pin):
            raise InvalidCredentialsError("Wrong courier id or PIN.")
        return courier

    def go_online(self, courier_id: str) -> Courier:
        with self._lock:
            courier = self._get_courier(courier_id)
            courier.go_online()
            self._couriers.save(courier)
            self._assign_waiting_jobs()
            return self._get_courier(courier_id)  # read again: it may have a job now

    def go_offline(self, courier_id: str) -> Courier:
        with self._lock:
            courier = self._get_courier(courier_id)
            courier.go_offline()
            self._couriers.save(courier)
            return courier

    # Asking twice for the same order gives the same answer, so Ordering can safely try again
    def assign(
        self,
        order_number: int,
        restaurant_name: str,
        restaurant_district: str,
        delivery_district: str,
        delivery_street: str,
    ) -> Courier | None:
        with self._lock:
            couriers = self._couriers.get_all()
            for courier in couriers:
                if courier.active_job is not None and courier.active_job.order_number == order_number:
                    return courier
            if any(job.order_number == order_number for job in self._queue.list_waiting()):
                return None
            job = DeliveryJob(
                order_number,
                restaurant_name,
                restaurant_district,
                delivery_district,
                delivery_street,
                requested_at=self._clock.now(),
            )
            nearest = self._dispatcher.nearest_free(job, couriers)
            if nearest is None:
                self._queue.add(job)
                return None
            nearest.assign(job)
            self._couriers.save(nearest)
            return nearest

    # Delivery checks the courier (BR-16), Ordering checks the status (BR-14); there is nothing to save here
    def pick_up(self, courier_id: str, order_number: int) -> Courier:
        courier = self._get_courier(courier_id)
        courier.check_has_job(order_number)
        self._ordering.mark_picked_up(order_number)
        return courier

    # Ordering is asked first: if it refuses or does not answer, the courier keeps the job
    def deliver(self, courier_id: str, order_number: int) -> Courier:
        with self._lock:
            courier = self._get_courier(courier_id)
            courier.check_has_job(order_number)
            self._ordering.mark_delivered(order_number)
            courier.complete_delivery()
            self._couriers.save(courier)
            self._assign_waiting_jobs()
            return self._get_courier(courier_id)  # read again: it may have the next job now

    # BR-15: oldest first. A job leaves the queue only after Ordering knows its courier.
    def _assign_waiting_jobs(self) -> None:
        for job in self._queue.list_waiting():
            courier = self._dispatcher.nearest_free(job, self._couriers.get_all())
            if courier is None:
                return
            try:
                self._ordering.assign_courier(job.order_number, courier.id, courier.name)
            except ServiceUnavailableError:  # the courier is still online, and the jobs keep waiting
                return
            except OrderStatusError:  # Ordering refuses this order now, so it must not block the others
                continue
            courier.assign(job)
            self._couriers.save(courier)
            self._queue.remove(job.order_number)

    def view_job(self, courier_id: str) -> CurrentJob | None:
        courier = self._get_courier(courier_id)

        job = courier.active_job

        if job is None:
            return None

        status = self._ordering.get_order_status(job.order_number)

        return CurrentJob(job=job, order_status=status)

    def _get_courier(self, courier_id: str) -> Courier:
        courier = self._couriers.get(courier_id)
        if courier is None:
            raise CourierNotFoundError(f"Courier {courier_id} not found.")
        return courier
