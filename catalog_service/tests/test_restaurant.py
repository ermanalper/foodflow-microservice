from datetime import datetime, time
from decimal import Decimal

import pytest

from domain.errors import InvalidPriceError, MenuItemNotFoundError
from domain.menu_item import MenuItem
from domain.money import Money
from domain.opening_interval import OpeningInterval
from domain.restaurant import Restaurant
from domain.restaurant_owner_role import RestaurantOwnerRole

MONDAY, FRIDAY, SUNDAY = 0, 4, 6
PRICE = Money(Decimal("90.00"))


def make_restaurant(
    hours: dict[int, OpeningInterval] | None = None,
    item_ids: tuple[str, ...] = (),
    cuisine: str = "Turkish",
    district: str = "Kadıköy",
) -> Restaurant:
    return Restaurant(
        "R01",
        "Kebapçı Mehmet",
        cuisine,
        district,
        Money(Decimal("150.00")),
        RestaurantOwnerRole("1111"),
        hours or {},
        {item_id: MenuItem(item_id, "Ayran", "Drink", PRICE) for item_id in item_ids},
    )


# 2026-11-23 is a Monday
@pytest.mark.parametrize(
    ("at", "expected"),
    [
        (datetime(2026, 11, 23, 9, 59), False),
        (datetime(2026, 11, 23, 10, 0), True),
        (datetime(2026, 11, 23, 22, 59), True),
        (datetime(2026, 11, 23, 23, 0), False),
        (datetime(2026, 11, 24, 12, 0), False),  # no hours on Tuesday: closed all day
    ],
)
def test_open_only_inside_the_hours_of_the_day(at: datetime, expected: bool) -> None:
    restaurant = make_restaurant({MONDAY: OpeningInterval(time(10), time(23))})
    assert restaurant.is_open_at(at) is expected

# 2026-11-27 is friday
@pytest.mark.parametrize(
    ("at", "expected"),
    [
        (datetime(2026, 11, 27, 1, 0), False), #friday 1 am
        (datetime(2026, 11, 27, 10, 59), False),
        (datetime(2026, 11, 27, 23, 30), True),
        (datetime(2026, 11, 28, 0, 0), True),
        (datetime(2026, 11, 28, 1, 59), True),
        (datetime(2026, 11, 28, 2, 0), False),
        (datetime(2026, 11, 28, 12, 0), False),
    ],
)
def test_hours_past_midnight_run_into_the_next_day(at: datetime, expected: bool) -> None:  # BR-10
    restaurant = make_restaurant({FRIDAY: OpeningInterval(time(11), time(2))}) # friday 11 AM to saturday 2 AM
    assert restaurant.is_open_at(at) is expected


def test_sunday_night_runs_into_monday() -> None:  # BR-10
    restaurant = make_restaurant(
        {SUNDAY: OpeningInterval(time(12), time(1)), # sunday 12 AM to monday 1 AM
         MONDAY: OpeningInterval(time(11), time(23))} # monday 11 am to 11 pm
    )
    assert restaurant.is_open_at(datetime(2026, 11, 23, 0, 30))
    assert not restaurant.is_open_at(datetime(2026, 11, 23, 1, 0))
    assert restaurant.is_open_at(datetime(2026, 11, 23, 11, 0))


@pytest.mark.parametrize(
    ("cuisine", "district", "expected"),
    [
        (None, None, True),
        ("", "", True),
        ("turkish", None, True),
        ("Italian", None, False),
        (None, "Kadıköy", True),
        (None, "Şişli", False),
        ("Turkish", "Kadıköy", True),
        ("Turkish", "Şişli", False),
        ("Italian", "Kadıköy", False),
    ],
)
def test_matches_every_given_filter(cuisine: str | None, district: str | None, expected: bool) -> None:
    assert make_restaurant().matches(cuisine, district) is expected


@pytest.mark.parametrize(
    ("district", "typed"),
    [("Kadıköy", "KADIKÖY"), ("Kadıköy", "kadıköy"), ("Şişli", "ŞİŞLİ"), ("Üsküdar", "üsküdar")],
)
def test_filter_ignores_case_of_turkish_letters(district: str, typed: str) -> None:
    assert make_restaurant(district=district).matches(None, typed)


def test_menu_item_is_found_by_id() -> None:
    assert make_restaurant(item_ids=("R01-01",)).get_menu_item("R01-01").id == "R01-01"


def test_unknown_menu_item_is_refused() -> None:
    with pytest.raises(MenuItemNotFoundError):
        make_restaurant().get_menu_item("R01-99")


def test_created_item_gets_the_next_id_and_joins_the_menu() -> None:  # CO8
    restaurant = make_restaurant(item_ids=("R01-01", "R01-07"))

    item = restaurant.create_menu_item("Künefe", "Dessert", PRICE)

    assert (item.id, item.name, item.category, item.price) == ("R01-08", "Künefe", "Dessert", PRICE)
    assert item.available
    assert restaurant.get_menu_item("R01-08") is item


def test_first_created_item_is_number_one() -> None:
    assert make_restaurant().create_menu_item("Künefe", "Dessert", PRICE).id == "R01-01"


def test_refused_item_does_not_join_the_menu() -> None:  # BR-1
    restaurant = make_restaurant()
    with pytest.raises(InvalidPriceError):
        restaurant.create_menu_item("Free", "Main", Money(Decimal("0")))
    assert restaurant.menu == {}


def test_menu_cannot_be_changed_from_outside() -> None:
    restaurant = make_restaurant(item_ids=("R01-01",))
    restaurant.menu.clear()
    assert len(restaurant.menu) == 1


def test_owner_pin() -> None:
    owner = make_restaurant().owner
    assert owner.matches_pin("1111")
    assert not owner.matches_pin("2222")
