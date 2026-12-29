from datetime import datetime

from domain.errors import MenuItemNotFoundError
from domain.menu_item import MenuItem
from domain.money import Money
from domain.opening_interval import OpeningInterval
from domain.restaurant_owner_role import RestaurantOwnerRole


# GRASP Information Expert (BR-10) & Creator: knows its opening hours and creates its MenuItems.
class Restaurant:
    def __init__(
        self,
        id: str,
        name: str,
        cuisine: str,
        district: str,
        min_basket: Money,
        owner: RestaurantOwnerRole,
        opening_hours: dict[int, OpeningInterval],
        menu: dict[str, MenuItem],
    ) -> None:
        self._id = id
        self._name = name
        self._cuisine = cuisine
        self._district = district
        self._min_basket = min_basket
        self._owner = owner
        self._opening_hours = dict(opening_hours)
        self._menu = dict(menu)

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def cuisine(self) -> str:
        return self._cuisine

    @property
    def district(self) -> str:
        return self._district

    @property
    def min_basket(self) -> Money:
        return self._min_basket

    @property
    def owner(self) -> RestaurantOwnerRole:
        return self._owner

    @property
    def opening_hours(self) -> dict[int, OpeningInterval]:
        return dict(self._opening_hours)

    @property
    def menu(self) -> dict[str, MenuItem]:
        return dict(self._menu)

    # BR-10: open in today's interval, or in the part of yesterday's that runs past midnight
    def is_open_at(self, at: datetime) -> bool:
        now = at.time()
        today = self._opening_hours.get(at.weekday())
        yesterday = self._opening_hours.get((at.weekday() - 1) % 7)
        if today is not None and today.start <= now and (today.crosses_midnight() or now < today.end):
            return True
        return yesterday is not None and yesterday.crosses_midnight() and now < yesterday.end

    # A missing or empty filter matches every restaurant
    def matches(self, cuisine: str | None, district: str | None) -> bool:
        return (not cuisine or _fold(cuisine) == _fold(self._cuisine)) and (
            not district or _fold(district) == _fold(self._district)
        )

    def get_menu_item(self, item_id: str) -> MenuItem:
        item = self._menu.get(item_id)
        if item is None:
            raise MenuItemNotFoundError(f"{self._name} has no menu item {item_id}.")
        return item

    def create_menu_item(self, name: str, category: str, price: Money) -> MenuItem:
        last = max((int(item_id.rsplit("-", 1)[-1]) for item_id in self._menu), default=0)
        item = MenuItem(f"{self._id}-{last + 1:02d}", name, category, price)
        self._menu[item.id] = item
        return item


# casefold() alone keeps ı apart from I, and turns İ into i plus a combining dot and upper-lower case normalization
def _fold(text: str) -> str:
    return text.casefold().replace("\u0307", "").replace("ı", "i")
