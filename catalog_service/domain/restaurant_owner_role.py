class RestaurantOwnerRole:
    def __init__(self, pin: str) -> None:
        self._pin = pin

    @property
    def pin(self) -> str:
        return self._pin

    def matches_pin(self, pin: str) -> bool:
        return pin == self._pin
