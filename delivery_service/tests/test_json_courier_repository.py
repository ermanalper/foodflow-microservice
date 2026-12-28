import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from domain.courier import Courier
from domain.delivery_job import DeliveryJob
from domain.errors import PersistenceError
from infrastructure.dal.json_courier_repository import JsonCourierRepository

REAL_SEED = Path(__file__).parent.parent / "data" / "couriers.json"
COURIER = {"id": "C01", "name": "Ahmet Şimşek", "district": "Kadıköy", "pin": "0111"}
JOB = DeliveryJob(1001, "Kebapçı Mehmet", "Kadıköy", "Üsküdar", "Çarşı Cad. 5", datetime(2026, 11, 20, 21, 30))


@pytest.fixture
def seed(tmp_path: Path) -> Path:
    path = tmp_path / "couriers.json"
    write(path, COURIER, {**COURIER, "id": "C02"})
    return path


@pytest.fixture
def state(tmp_path: Path) -> Path:
    return tmp_path / "state" / "couriers.json"


def write(path: Path, *couriers: dict[str, Any]) -> None:
    path.write_text(json.dumps({"couriers": couriers}), encoding="utf-8")


def test_first_start_reads_the_seed(seed: Path, state: Path) -> None:
    courier = JsonCourierRepository(seed, state).get("C01")

    assert courier is not None
    assert (courier.id, courier.name, courier.current_district) == ("C01", "Ahmet Şimşek", "Kadıköy")
    assert courier.matches_pin("0111")
    assert not courier.online
    assert courier.active_job is None


def test_saved_courier_is_there_after_a_restart(seed: Path, state: Path) -> None:
    seed_before = seed.read_bytes()
    JsonCourierRepository(seed, state).save(
        Courier("C01", "Ahmet Şimşek", "0111", "Üsküdar", online=True, active_job=JOB)
    )

    restarted = JsonCourierRepository(seed, state)

    courier = restarted.get("C01")
    assert courier is not None
    assert (courier.current_district, courier.online, courier.active_job) == ("Üsküdar", True, JOB)
    assert [each.id for each in restarted.get_all()] == ["C01", "C02"]
    assert seed.read_bytes() == seed_before


def test_unknown_courier_is_none(seed: Path, state: Path) -> None:
    assert JsonCourierRepository(seed, state).get("C99") is None


@pytest.mark.parametrize(
    "content",
    [
        "{",
        "[]",
        '{"couriers": [{"id": "C01"}]}',
        json.dumps({"couriers": [COURIER, COURIER]}),
        json.dumps({"couriers": [{**COURIER, "online": "false"}]}),
        json.dumps({"couriers": [{**COURIER, "activeJob": {"orderNumber": 1001}}]}),
    ],
)
def test_damaged_state_stops_the_start(seed: Path, state: Path, content: str) -> None:  # BR-18
    state.parent.mkdir()
    state.write_text(content, encoding="utf-8")

    with pytest.raises(PersistenceError):
        JsonCourierRepository(seed, state)
    assert state.read_text(encoding="utf-8") == content


def test_missing_seed_stops_the_start(tmp_path: Path, state: Path) -> None:
    with pytest.raises(PersistenceError):
        JsonCourierRepository(tmp_path / "missing.json", state)


def test_real_seed_file_is_read(state: Path) -> None:
    couriers = JsonCourierRepository(REAL_SEED, state).get_all()

    assert [courier.id for courier in couriers] == ["C01", "C02", "C03", "C04", "C05", "C06"]
