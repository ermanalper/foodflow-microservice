import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any

from domain.courier import Courier
from domain.delivery_job import DeliveryJob
from domain.errors import PersistenceError
from domain.repositories.courier_repository import CourierRepository


# Reads the state file on every call, so a courier that was changed but not saved is simply lost.
class JsonCourierRepository(CourierRepository):
    def __init__(self, seed_path: Path, state_path: Path) -> None:
        self._state_path = state_path
        self._lock = Lock()  # FastAPI runs requests in separate threads
        if not state_path.exists():  # first start: the seed file itself never changes
            self._write(self._read(seed_path))
        self._read(state_path)  # BR-18: a damaged file stops the service at start

    def get(self, courier_id: str) -> Courier | None:
        with self._lock:
            return self._read(self._state_path).get(courier_id)

    def get_all(self) -> list[Courier]:
        with self._lock:
            return list(self._read(self._state_path).values())

    def save(self, courier: Courier) -> None:
        with self._lock:
            couriers = self._read(self._state_path)
            couriers[courier.id] = courier
            self._write(couriers)

    def _read(self, path: Path) -> dict[str, Courier]:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise PersistenceError(f"Cannot read {path}: {error}") from error
        try:
            rows = json.loads(text)["couriers"]
            couriers = {row["id"]: self._to_courier(row) for row in rows}
            if len(couriers) != len(rows):  # a repeated id would silently drop data
                raise ValueError("an id appears twice")
            return couriers
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise PersistenceError(f"The courier file {path} is damaged: {error!r}") from error

    def _write(self, couriers: dict[str, Courier]) -> None:
        content = {"couriers": [self._to_dict(courier) for courier in couriers.values()]}
        # a temporary file is written first, so a failed write never leaves a half-written file
        temp = self._state_path.with_name(self._state_path.name + ".tmp")
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
            temp.replace(self._state_path)
        except OSError as error:
            raise PersistenceError(f"Cannot write {self._state_path}: {error}") from error

    def _to_dict(self, courier: Courier) -> dict[str, Any]:
        job = courier.active_job
        return {
            "id": courier.id,
            "name": courier.name,
            "pin": courier.pin,
            "district": courier.current_district,
            "online": courier.online,
            "activeJob": None if job is None else self._job_to_dict(job),
        }

    def _job_to_dict(self, job: DeliveryJob) -> dict[str, Any]:
        return {
            "orderNumber": job.order_number,
            "restaurantName": job.restaurant_name,
            "restaurantDistrict": job.restaurant_district,
            "deliveryDistrict": job.delivery_district,
            "deliveryStreet": job.delivery_street,
            "requestedAt": job.requested_at.isoformat(),
        }

    # The seed file has no "online" and "activeJob": a new courier is offline and free
    def _to_courier(self, data: dict[str, Any]) -> Courier:
        online = data.get("online", False)
        if not isinstance(online, bool):
            raise ValueError(f"online must be true or false, not {online!r}")
        job = data.get("activeJob")
        return Courier(
            id=data["id"],
            name=data["name"],
            pin=data["pin"],
            current_district=data["district"],
            online=online,
            active_job=None if job is None else self._to_job(job),
        )

    def _to_job(self, data: dict[str, Any]) -> DeliveryJob:
        return DeliveryJob(
            order_number=data["orderNumber"],
            restaurant_name=data["restaurantName"],
            restaurant_district=data["restaurantDistrict"],
            delivery_district=data["deliveryDistrict"],
            delivery_street=data["deliveryStreet"],
            requested_at=datetime.fromisoformat(data["requestedAt"]),
        )
