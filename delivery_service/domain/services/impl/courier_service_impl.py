from domain.courier import Courier
from domain.errors import CourierNotFoundError, InvalidCredentialsError
from domain.repositories.courier_repository import CourierRepository
from domain.services.interfaces.courier_service import CourierService


class CourierServiceImpl(CourierService):
    def __init__(self, couriers: CourierRepository) -> None:
        self._couriers = couriers

    # The same message for a wrong id and a wrong PIN, so nobody can find out which ids exist
    def login(self, courier_id: str, pin: str) -> Courier:
        courier = self._couriers.get(courier_id)
        if courier is None or not courier.matches_pin(pin):
            raise InvalidCredentialsError("Wrong courier id or PIN.")
        return courier

    def go_online(self, courier_id: str) -> Courier:
        courier = self._get_courier(courier_id)
        courier.go_online()
        self._couriers.save(courier)
        return courier

    def go_offline(self, courier_id: str) -> Courier:
        courier = self._get_courier(courier_id)
        courier.go_offline()
        self._couriers.save(courier)
        return courier

    def _get_courier(self, courier_id: str) -> Courier:
        courier = self._couriers.get(courier_id)
        if courier is None:
            raise CourierNotFoundError(f"Courier {courier_id} not found.")
        return courier
