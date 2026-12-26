import pytest

from domain.address import Address
from domain.errors import MissingAddressError


@pytest.mark.parametrize(("district", "street"), [("", "Moda Cad. 1"), ("Kadıköy", ""), ("Kadıköy", "  ")])
def test_district_and_street_are_required(district: str, street: str) -> None:  # BR-4
    with pytest.raises(MissingAddressError):
        Address(district, street)
