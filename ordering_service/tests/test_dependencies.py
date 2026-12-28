import shutil
from pathlib import Path

import pytest

import dependencies


@pytest.fixture(autouse=True)
def fresh_instances(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    shutil.copy(dependencies.DATA_DIR / "districts.json", tmp_path)
    monkeypatch.setattr(dependencies, "DATA_DIR", tmp_path)
    for name in (
        "district_repository",
        "district_map",
        "customer_repository",
        "order_repository",
        "catalog_client",
        "clock",
        "customer_service",
        "order_service",
        "delivery_client",
    ):
        monkeypatch.setattr(dependencies, f"_{name}_instance", None)


def test_the_same_objects_are_given_every_time() -> None:
    assert dependencies.get_district_repository() is dependencies.get_district_repository()
    assert dependencies.get_district_map() is dependencies.get_district_map()
    assert dependencies.get_customer_repository() is dependencies.get_customer_repository()
    assert dependencies.get_catalog_client() is dependencies.get_catalog_client()
    assert dependencies.get_clock() is dependencies.get_clock()
    assert dependencies.get_customer_service() is dependencies.get_customer_service()
    assert dependencies.get_order_repository() is dependencies.get_order_repository()
    assert dependencies.get_order_service() is dependencies.get_order_service()
    assert dependencies.get_delivery_client() is dependencies.get_delivery_client()