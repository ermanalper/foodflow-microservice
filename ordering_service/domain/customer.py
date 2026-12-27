from domain.address import Address
from domain.cart import Cart
from domain.district_map import DistrictMap
from domain.errors import InvalidEmailError
from domain.menu_item_info import MenuItemInfo
from domain.order import Order
from domain.restaurant_info import RestaurantInfo


class Customer:
    def __init__(self, email: str, name: str, surname: str, address: Address, cart: Cart | None = None) -> None:
        if "@" not in email:  # BR-8
            raise InvalidEmailError("The email address must contain \"@\".")
        self._email = email
        self._name = name
        self._surname = surname
        self._address = address
        self._cart = Cart() if cart is None else cart

    @property
    def email(self) -> str:
        return self._email

    @property
    def name(self) -> str:
        return self._name

    @property
    def surname(self) -> str:
        return self._surname

    @property
    def address(self) -> Address:
        return self._address

    @property
    def cart(self) -> Cart:
        return self._cart

    def place_order(
        self,
        order_number: int,
        restaurant: RestaurantInfo,
        menu: dict[str, MenuItemInfo],
        districts: DistrictMap,
    ) -> Order:
        raise NotImplementedError #TODO
