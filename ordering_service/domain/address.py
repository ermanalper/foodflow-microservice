from dataclasses import dataclass

from domain.errors import MissingAddressError


@dataclass(frozen=True)
class Address:
    district: str
    street: str

    def __post_init__(self) -> None:
        if not self.district.strip() or not self.street.strip():
            raise MissingAddressError("A delivery address needs a district and a street.")
