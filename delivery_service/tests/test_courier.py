from datetime import datetime

import pytest

from domain.courier import Courier
from domain.delivery_job import DeliveryJob
from domain.errors import CourierHasActiveJobError, NotAssignedCourierError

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


def test_only_the_own_order_passes_the_check() -> None:  # BR-16
    courier = Courier("C01", "Ahmet Şimşek", "1111", "Kadıköy", online=True, active_job=JOB)

    courier.check_has_job(1001)
    with pytest.raises(NotAssignedCourierError, match="1002"):
        courier.check_has_job(1002)
    with pytest.raises(NotAssignedCourierError):
        Courier("C02", "Elif Demir", "2222", "Beşiktaş").check_has_job(1001)


def test_after_a_delivery_the_courier_is_free_in_the_delivery_district() -> None:  # BR-15
    courier = Courier("C01", "Ahmet Şimşek", "1111", "Kadıköy", online=True, active_job=JOB)

    courier.complete_delivery()

    assert courier.current_district == "Üsküdar"
    assert courier.is_free()
