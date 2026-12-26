from typing import ClassVar

from domain.errors import InvalidQuantityError


# BR-1: the quantity is always between MIN_QUANTITY and MAX_QUANTITY
class CartLine:
    MIN_QUANTITY: ClassVar[int] = 1
    MAX_QUANTITY: ClassVar[int] = 20

    def __init__(self, item_id: str, quantity: int) -> None:
        self._check_quantity(quantity)
        self._item_id = item_id
        self._quantity = quantity

    @property
    def item_id(self) -> str:
        return self._item_id

    @property
    def quantity(self) -> int:
        return self._quantity

    def increase(self, amount: int) -> None:
        self._check_quantity(amount)
        if self._quantity + amount > self.MAX_QUANTITY:
            raise InvalidQuantityError(
                f"You already have {self._quantity} of this item in your cart. The maximum is {self.MAX_QUANTITY}."
            )
        self._quantity += amount

    def change_quantity(self, quantity: int) -> None:
        self._check_quantity(quantity)
        self._quantity = quantity

    def _check_quantity(self, quantity: int) -> None:
        if not self.MIN_QUANTITY <= quantity <= self.MAX_QUANTITY:
            raise InvalidQuantityError(f"Quantity must be between {self.MIN_QUANTITY} and {self.MAX_QUANTITY}.")
