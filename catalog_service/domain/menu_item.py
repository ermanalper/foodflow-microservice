from domain.errors import InvalidPriceError
from domain.money import Money


# GRASP Information Expert: owns its price and refuses non-positive values (BR-1).
class MenuItem:
    def __init__(self, id: str, name: str, category: str, price: Money, available: bool = True) -> None:
        self._id = id
        self._name = name
        self._category = category
        self._available = available
        self.change_price(price)

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def category(self) -> str:
        return self._category

    @property
    def price(self) -> Money:
        return self._price

    @property
    def available(self) -> bool:
        return self._available

    def change_price(self, new_price: Money) -> None:
        if not new_price.is_positive():  # BR-1
            raise InvalidPriceError("The price must be positive.")
        self._price = new_price

    def set_available(self, available: bool) -> None:
        self._available = available
