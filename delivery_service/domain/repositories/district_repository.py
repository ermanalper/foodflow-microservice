from typing import Protocol

from domain.district_map import DistrictMap


class DistrictRepository(Protocol):
    def load(self) -> DistrictMap: ...
