from pathlib import Path

import pytest

from domain.errors import PersistenceError
from domain.repositories.district_repository import DistrictRepository
from infrastructure.dal.json_district_repository import JsonDistrictRepository

DISTRICTS_FILE = Path(__file__).parent.parent / "data" / "districts.json"


def test_loads_the_starting_data() -> None:
    repository: DistrictRepository = JsonDistrictRepository(DISTRICTS_FILE)

    districts = repository.load()

    assert districts.distance_km("Üsküdar", "Kadıköy") == 5.2
    assert districts.distance_km("Kadıköy", "Kadıköy") == 2.0


@pytest.mark.parametrize("content", [None, "", "{}", '{"sameDistrictKm": 0, "distances": []}'])
def test_missing_or_damaged_file_is_refused(tmp_path: Path, content: str | None) -> None:
    path = tmp_path / "districts.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")

    with pytest.raises(PersistenceError):
        JsonDistrictRepository(path).load()
