"""Only what is special to the JSON file; the rest is in test_customer_repository.py."""

import json
from pathlib import Path
from typing import Any

import pytest

from domain.errors import PersistenceError
from infrastructure.dal.json_customer_repository import JsonCustomerRepository


def saved_customer(**changes: Any) -> dict[str, Any]:
    return {
        "email": "ayse@example.com",
        "name": "Ayşe",
        "surname": "Yılmaz",
        "address": {"district": "Kadıköy", "street": "Moda Cad. 1"},
        "cart": {"restaurantId": "R1", "lines": [{"itemId": "M1", "quantity": 2}]},
        **changes,
    }


def test_reads_the_file_format(tmp_path: Path) -> None:
    path = tmp_path / "customers.json"
    path.write_text(json.dumps({"customers": [saved_customer()]}), encoding="utf-8")

    assert JsonCustomerRepository(path).get("ayse@example.com") is not None


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{ not json",
        "[]",
        "{}",
        json.dumps({"customers": [{"email": "ayse@example.com"}]}),
        json.dumps({"customers": [saved_customer(), saved_customer()]}),
        json.dumps({"customers": [saved_customer(cart={"restaurantId": None, "lines": [{"itemId": "M1", "quantity": 1}]})]}),
        json.dumps({"customers": [saved_customer(cart={"restaurantId": "R1", "lines": [{"itemId": "M1", "quantity": 21}]})]}),
    ],
)
def test_damaged_file_is_refused_at_start_and_kept(tmp_path: Path, content: str) -> None:  # BR-18
    path = tmp_path / "customers.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(PersistenceError):
        JsonCustomerRepository(path)
    assert path.read_text(encoding="utf-8") == content
