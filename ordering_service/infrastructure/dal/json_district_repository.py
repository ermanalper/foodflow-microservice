import json
from pathlib import Path

from domain.district_map import DistrictMap
from domain.errors import PersistenceError
from domain.repositories.district_repository import DistrictRepository


# GRASP Pure Fabrication & SOLID DIP: implements DistrictRepository with hand-written JSON mapping.
class JsonDistrictRepository(DistrictRepository):
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> DistrictMap:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            distances = {frozenset({row["a"], row["b"]}): row["km"] for row in data["distances"]}
            return DistrictMap(distances, data["sameDistrictKm"])
        except (OSError, KeyError, TypeError, ValueError) as error:
            raise PersistenceError(f"Cannot load the districts from {self._path}: {error!r}") from error
