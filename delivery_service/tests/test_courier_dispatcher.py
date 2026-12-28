from datetime import datetime

import pytest

from domain.courier import Courier
from domain.courier_dispatcher import CourierDispatcher
from domain.delivery_job import DeliveryJob
from domain.district_map import DistrictMap

JOB = DeliveryJob(1001, "Kebapçı Mehmet", "Kadıköy", "Üsküdar", "Çarşı Cad. 5", datetime(2026, 11, 20, 21, 30))


@pytest.fixture
def dispatcher() -> CourierDispatcher:
    distances = {frozenset({"Kadıköy", "Üsküdar"}): 5.2, frozenset({"Kadıköy", "Maltepe"}): 9.0}
    return CourierDispatcher(DistrictMap(distances, same_district_km=2.0))


def courier(id: str, district: str, online: bool = True, job: DeliveryJob | None = None) -> Courier:
    return Courier(id, f"Courier {id}", "1111", district, online, job)


def test_nearest_to_the_restaurant_is_chosen(dispatcher: CourierDispatcher) -> None:  # BR-15
    couriers = [courier("C01", "Maltepe"), courier("C02", "Üsküdar"), courier("C03", "Kadıköy")]

    assert dispatcher.nearest_free(JOB, couriers) is couriers[2]


def test_lowest_id_wins_a_tie(dispatcher: CourierDispatcher) -> None:  # BR-15
    couriers = [courier("C05", "Üsküdar"), courier("C02", "Üsküdar"), courier("C04", "Üsküdar")]

    assert dispatcher.nearest_free(JOB, couriers) is couriers[1]


def test_offline_and_busy_couriers_are_skipped(dispatcher: CourierDispatcher) -> None:  # BR-16
    couriers = [
        courier("C01", "Kadıköy", online=False),
        courier("C02", "Kadıköy", job=JOB),
        courier("C03", "Maltepe"),
    ]

    assert dispatcher.nearest_free(JOB, couriers) is couriers[2]
    assert dispatcher.nearest_free(JOB, couriers[:2]) is None
