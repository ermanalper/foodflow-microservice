from decimal import Decimal

import pytest

from domain.district_map import DistrictMap
from domain.errors import UnknownDistrictError
from domain.money import Money


@pytest.fixture
def districts() -> DistrictMap:
    return DistrictMap(
        {
            frozenset({"Kadıköy", "Üsküdar"}): 5.2,
            frozenset({"Kadıköy", "Maltepe"}): 9.0,
        },
        same_district_km=2.0,
    )


def test_contains(districts: DistrictMap) -> None:
    assert districts.contains("Kadıköy")
    assert districts.contains("Üsküdar")
    assert not districts.contains("Ankara")


def test_distance_is_the_same_in_both_directions(districts: DistrictMap) -> None:
    assert districts.distance_km("Kadıköy", "Üsküdar") == 5.2
    assert districts.distance_km("Üsküdar", "Kadıköy") == 5.2


def test_distance_inside_one_district(districts: DistrictMap) -> None:
    assert districts.distance_km("Kadıköy", "Kadıköy") == 2.0


@pytest.mark.parametrize(
    ("a", "b"),
    [("Kadıköy", "Ankara"), ("Ankara", "Ankara"), ("Üsküdar", "Maltepe")],
)
def test_unknown_distance_is_refused(districts: DistrictMap, a: str, b: str) -> None:
    with pytest.raises(UnknownDistrictError):
        districts.distance_km(a, b)


@pytest.mark.parametrize(
    ("to", "fee"),
    [
        ("Kadıköy", "29.00"),  # 15 + 7 x 2
        ("Üsküdar", "57.00"),  # 5.2 km -> 6 started km: 15 + 7 x 6
        ("Maltepe", "78.00"),  # exactly 9 km: 15 + 7 x 9
    ],
)
def test_delivery_fee_per_started_km(districts: DistrictMap, to: str, fee: str) -> None:  # BR-12
    assert districts.delivery_fee("Kadıköy", to) == Money(Decimal(fee))


@pytest.mark.parametrize(("km", "same_km"), [(0.0, 2.0), (-1.0, 2.0), (5.0, 0.0)])
def test_distances_must_be_positive(km: float, same_km: float) -> None:
    with pytest.raises(ValueError):
        DistrictMap({frozenset({"Kadıköy", "Üsküdar"}): km}, same_km)
