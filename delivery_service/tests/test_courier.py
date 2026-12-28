from datetime import datetime

import pytest

from domain.courier import Courier
from domain.delivery_job import DeliveryJob
from domain.errors import CourierHasActiveJobError

JOB = DeliveryJob(1001, "Kebapçı Mehmet", "Kadıköy", "Üsküdar", "Çarşı Cad. 5", datetime(2026, 11, 20, 21, 30))


def test_new_courier_is_offline_and_has_no_job() -> None:
    courier = Courier("C01", "Ahmet Şimşek", "1111", "Kadıköy")

    assert not courier.online
    assert courier.active_job is None


def test_only_the_own_pin_matches() -> None:
    courier = Courier("C01", "Ahmet Şimşek", "0111", "Kadıköy")

    assert courier.matches_pin("0111")
    assert not courier.matches_pin("111")


def test_free_courier_goes_online_and_offline() -> None:
    courier = Courier("C01", "Ahmet Şimşek", "1111", "Kadıköy")

    courier.go_online()
    assert courier.online
    courier.go_offline()
    assert not courier.online


def test_courier_with_a_job_cannot_go_offline() -> None:  # BR-16
    courier = Courier("C01", "Ahmet Şimşek", "1111", "Kadıköy", online=True, active_job=JOB)

    with pytest.raises(CourierHasActiveJobError, match="1001"):
        courier.go_offline()
    assert courier.online


def test_only_an_online_courier_without_a_job_is_free() -> None:
    courier = Courier("C01", "Ahmet Şimşek", "1111", "Kadıköy")
    assert not courier.is_free()
    courier.go_online()
    assert courier.is_free()
    courier.assign(JOB)
    assert not courier.is_free()


def test_courier_has_at_most_one_job() -> None:  # BR-16
    courier = Courier("C01", "Ahmet Şimşek", "1111", "Kadıköy", online=True, active_job=JOB)

    with pytest.raises(CourierHasActiveJobError):
        courier.assign(JOB)
