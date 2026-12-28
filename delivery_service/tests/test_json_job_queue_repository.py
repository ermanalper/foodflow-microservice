import json
from datetime import datetime
from pathlib import Path

import pytest

from domain.delivery_job import DeliveryJob
from domain.errors import PersistenceError
from infrastructure.dal.json_job_queue_repository import JsonJobQueueRepository


def job(order_number: int, minute: int) -> DeliveryJob:
    at = datetime(2026, 11, 20, 21, minute)
    return DeliveryJob(order_number, "Kebapçı Mehmet", "Kadıköy", "Üsküdar", "Çarşı Cad. 5", at)


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "state" / "job_queue.json"


def test_no_file_means_nothing_waits(path: Path) -> None:  # BR-18
    assert JsonJobQueueRepository(path).list_waiting() == []


def test_waiting_jobs_are_there_after_a_restart_oldest_first(path: Path) -> None:  # BR-15
    queue = JsonJobQueueRepository(path)
    for each in (job(1003, 31), job(1001, 35), job(1002, 33)):
        queue.add(each)
    queue.remove(1002)

    assert JsonJobQueueRepository(path).list_waiting() == [job(1003, 31), job(1001, 35)]


@pytest.mark.parametrize("content", ["{", "[]", '{"jobs": [{"orderNumber": 1001}]}'])
def test_damaged_file_stops_the_start(path: Path, content: str) -> None:  # BR-18
    path.parent.mkdir()
    path.write_text(content, encoding="utf-8")

    with pytest.raises(PersistenceError):
        JsonJobQueueRepository(path)


def test_repeated_order_is_damaged_data(path: Path) -> None:
    JsonJobQueueRepository(path).add(job(1001, 31))
    row = json.loads(path.read_text(encoding="utf-8"))["jobs"][0]
    path.write_text(json.dumps({"jobs": [row, row]}), encoding="utf-8")

    with pytest.raises(PersistenceError):
        JsonJobQueueRepository(path)
