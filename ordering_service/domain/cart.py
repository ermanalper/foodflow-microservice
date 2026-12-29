from collections.abc import Sequence
from decimal import Decimal

from domain.cart_line import CartLine
from domain.errors import (
    BelowMinimumBasketError,
    EmptyCartError,
    ItemNotInCartError,
    ItemUnavailableError,
    MenuItemNotFoundError,
    MultipleRestaurantsError,
    RestaurantClosedError,
)
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.order_line import OrderLine
from domain.restaurant_info import RestaurantInfo


# GRASP Information Expert: enforces single-restaurant, availability, and minimum-basket cart rules.
class Cart:
    # the parameters are for restoring a saved cart
    def __init__(self, restaurant_id: str | None = None, lines: Sequence[CartLine] = ()) -> None:
        if (restaurant_id is None) != (not lines):
            raise ValueError("A cart has a restaurant exactly when it has lines")
        if len({line.item_id for line in lines}) != len(lines):
            raise ValueError("A cart has one line per item")
        self._restaurant_id = restaurant_id
        self._lines = list(lines)

    @property
    def restaurant_id(self) -> str | None:
        return self._restaurant_id

    @property
    def lines(self) -> list[CartLine]:
        return list(self._lines)

    def is_empty(self) -> bool:
        return not self._lines

    def add_item(self, restaurant: RestaurantInfo, item: MenuItemInfo, quantity: int) -> None:
        self._check_open(restaurant)
        if not item.available:
            raise ItemUnavailableError(f"{item.name} is not available now.")
        if self._restaurant_id is not None and self._restaurant_id != restaurant.id:
            raise MultipleRestaurantsError("Your cart has items from another restaurant.")
        line = self._find_line(item.item_id)
        if line is not None:
            line.increase(quantity)
            return
        # the line is created first, so an invalid quantity leaves the cart unchanged
        self._lines.append(CartLine(item.item_id, quantity))
        self._restaurant_id = restaurant.id

    def change_quantity(self, item_id: str, quantity: int) -> None:
        self._get_line(item_id).change_quantity(quantity)

    def remove_item(self, item_id: str) -> None:
        self._lines.remove(self._get_line(item_id))
        if self.is_empty():
            self._restaurant_id = None

    def clear(self) -> None:
        self._lines.clear()
        self._restaurant_id = None

    def check_can_order(self, restaurant: RestaurantInfo, menu: dict[str, MenuItemInfo]) -> None:
        if self.is_empty():
            raise EmptyCartError("Your cart is empty.")
        self._check_open(restaurant)
        lines = self.price_lines(menu)
        for line in lines:
            if not menu[line.item_id].available:
                raise ItemUnavailableError(f"{line.name} is not available now. Remove it from your cart.")
        subtotal = sum((line.line_total() for line in lines), Money(Decimal(0)))
        if subtotal < restaurant.min_basket:
            raise BelowMinimumBasketError(
                f"The subtotal {subtotal.amount:.2f} TL is below the minimum basket "
                f"{restaurant.min_basket.amount:.2f} TL of {restaurant.name}."
            )

    def price_lines(self, menu: dict[str, MenuItemInfo]) -> list[OrderLine]:
        priced: list[OrderLine] = []
        for line in self._lines:
            item = menu.get(line.item_id)
            if item is None:
                raise MenuItemNotFoundError(f"Item {line.item_id} is not on the menu.")
            priced.append(OrderLine(item.item_id, item.name, item.price, line.quantity))
        return priced

    def _find_line(self, item_id: str) -> CartLine | None:
        return next((line for line in self._lines if line.item_id == item_id), None)

    def _get_line(self, item_id: str) -> CartLine:
        line = self._find_line(item_id)
        if line is None:
            raise ItemNotInCartError(f"Item {item_id} is not in your cart.")
        return line

    def _check_open(self, restaurant: RestaurantInfo) -> None:
        if not restaurant.is_open:
            raise RestaurantClosedError(f"{restaurant.name} is closed now.")
