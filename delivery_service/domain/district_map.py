from domain.errors import UnknownDistrictError


class DistrictMap:
    def __init__(self, distances: dict[frozenset[str], float], same_district_km: float) -> None:
        if same_district_km <= 0 or any(km <= 0 for km in distances.values()):
            raise ValueError("Distances must be positive")
        self._distances = dict(distances)
        self._same_district_km = same_district_km

    def distance_km(self, a: str, b: str) -> float:
        if a == b and any(a in pair for pair in self._distances):
            return self._same_district_km
        km = self._distances.get(frozenset({a, b}))
        if km is None:
            raise UnknownDistrictError(f"No distance is known between {a} and {b}.")
        return km
