import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import dependencies
from domain.errors import PersistenceError
from main import app


@pytest.fixture(autouse=True)
def fresh_instances(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for file in ("couriers.json", "districts.json"):
        shutil.copy(dependencies.DATA_DIR / file, tmp_path)
    monkeypatch.setattr(dependencies, "DATA_DIR", tmp_path)
    for name in (
        "courier_repository",
        "job_queue_repository",
        "district_repository",
        "courier_dispatcher",
        "ordering_client",
        "clock",
        "courier_service",
    ):
        monkeypatch.setattr(dependencies, f"_{name}_instance", None)


def test_the_same_objects_are_given_every_time() -> None:
    assert dependencies.get_courier_repository() is dependencies.get_courier_repository()
    assert dependencies.get_job_queue_repository() is dependencies.get_job_queue_repository()
    assert dependencies.get_courier_dispatcher() is dependencies.get_courier_dispatcher()
    assert dependencies.get_ordering_client() is dependencies.get_ordering_client()
    assert dependencies.get_clock() is dependencies.get_clock()
    assert dependencies.get_courier_service() is dependencies.get_courier_service()


def test_service_starts_with_the_real_couriers() -> None:
    with TestClient(app) as client:
        assert client.post("/couriers/C06/online").json()["district"] == "Maltepe"


@pytest.mark.parametrize("file", ["couriers.json", "districts.json", "state/job_queue.json"])
def test_damaged_data_stops_the_service_at_start(tmp_path: Path, file: str) -> None:  # BR-18
    (tmp_path / "state").mkdir()
    (tmp_path / file).write_text("{", encoding="utf-8")

    with pytest.raises(PersistenceError), TestClient(app):
        pass
