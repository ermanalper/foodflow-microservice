import json
from pathlib import Path
from threading import Lock

from domain.delivery_job import DeliveryJob
from domain.errors import PersistenceError
from domain.repositories.job_queue_repository import JobQueueRepository
from infrastructure.dal.delivery_job_mapping import job_to_dict, to_job


# GRASP Pure Fabrication & SOLID DIP: implements JobQueueRepository with hand-written JSON mapping.
class JsonJobQueueRepository(JobQueueRepository):
    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = Lock()  # FastAPI runs requests in separate threads
        self._read()  # BR-18: a damaged file stops the service at start

    # The oldest job is the first one (BR-15)
    def list_waiting(self) -> list[DeliveryJob]:
        with self._lock:
            return sorted(self._read(), key=lambda job: job.requested_at)

    def add(self, job: DeliveryJob) -> None:
        with self._lock:
            self._write([*self._read(), job])

    def remove(self, order_number: int) -> None:
        with self._lock:
            self._write([job for job in self._read() if job.order_number != order_number])

    def _read(self) -> list[DeliveryJob]:
        try:
            text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:  # nothing has waited yet
            return []
        except (OSError, UnicodeDecodeError) as error:
            raise PersistenceError(f"Cannot read {self._path}: {error}") from error
        try:
            jobs = [to_job(row) for row in json.loads(text)["jobs"]]
            if len({job.order_number for job in jobs}) != len(jobs):
                raise ValueError("an order appears twice")
            return jobs
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise PersistenceError(f"The queue file {self._path} is damaged: {error!r}") from error

    def _write(self, jobs: list[DeliveryJob]) -> None:
        content = {"jobs": [job_to_dict(job) for job in jobs]}
        # a temporary file is written first, so a failed write never leaves a half-written file
        temp = self._path.with_name(self._path.name + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
            temp.replace(self._path)
        except OSError as error:
            raise PersistenceError(f"Cannot write {self._path}: {error}") from error
