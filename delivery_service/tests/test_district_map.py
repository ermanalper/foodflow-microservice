import pytest

from domain.district_map import DistrictMap
from domain.errors import UnknownDistrictError


@pytest.fixture
def districts() -> DistrictMap:
    return DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): 5.2}, same_district_km=2.0)


def test_distance_is_the_same_in_both_directions(districts: DistrictMap) -> None:
    assert districts.distance_km("Kadıköy", "Üsküdar") == 5.2
    assert districts.distance_km("Üsküdar", "Kadıköy") == 5.2


def test_distance_inside_one_district(districts: DistrictMap) -> None:
    assert districts.distance_km("Kadıköy", "Kadıköy") == 2.0


@pytest.mark.parametrize("b", ["Kadıköy", "Ankara"])
def test_unknown_district_is_refused(districts: DistrictMap, b: str) -> None:
    with pytest.raises(UnknownDistrictError):
        districts.distance_km("Ankara", b)
