from decimal import Decimal
from math import ceil
from typing import ClassVar

from domain.errors import UnknownDistrictError
from domain.money import Money


# GRASP Information Expert: knows district distances and computes distance-based delivery fees (BR-12).
class DistrictMap:
    BASE_FEE: ClassVar[Money] = Money(Decimal("15.00"))
    FEE_PER_KM: ClassVar[Money] = Money(Decimal("7.00"))

    def __init__(self, distances: dict[frozenset[str], float], same_district_km: float) -> None:
        if same_district_km <= 0 or any(km <= 0 for km in distances.values()):
            raise ValueError("Distances must be positive")
        self._distances = dict(distances)
        self._same_district_km = same_district_km

    def contains(self, district: str) -> bool:
        return any(district in pair for pair in self._distances)

    def distance_km(self, a: str, b: str) -> float:
        if a == b and self.contains(a):
            return self._same_district_km
        km = self._distances.get(frozenset({a, b}))
        if km is None:
            raise UnknownDistrictError(f"No distance is known between {a} and {b}.")
        return km

    # BR-12: every started kilometre is paid
    def delivery_fee(self, a: str, b: str) -> Money:
        return self.BASE_FEE + self.FEE_PER_KM * ceil(self.distance_km(a, b))
