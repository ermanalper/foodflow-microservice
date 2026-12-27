from collections.abc import Callable
from typing import Any

import pytest

from clients.catalog_client import CatalogClient
from clients.ordering_client import OrderingClient
from command_loop import CommandLoop
from controllers.customer_controller import CustomerController
from errors import ServiceError
from session import Role, Session

EMAIL = "ayse@example.com"
REGISTER = ["register", "Ayşe", "Yılmaz", EMAIL, "Kadıköy", "Moda 1"]

Run = Callable[..., str]


class FakeOrderingClient(OrderingClient):
    def __init__(self) -> None:
        self.customers: dict[str, dict[str, str]] = {}
        self.added: list[tuple[str, str, int]] = []

    def register(self, customer: dict[str, str]) -> dict[str, Any]:
        if customer["email"] in self.customers:
            raise ServiceError("already registered")
        self.customers[customer["email"]] = customer
        return customer

    def get_customer(self, email: str) -> dict[str, Any]:
        if email not in self.customers:
            raise ServiceError("not found")
        return self.customers[email]

    def get_cart(self, email: str) -> dict[str, Any]:
        lines = [
            {"item_id": item_id, "name": "Lahmacun", "price": "140.5", "quantity": quantity, "line_total": "281.0"}
            for customer, item_id, quantity in self.added
            if customer == email
        ]
        return {
            "restaurant_name": "Usta",
            "lines": lines,
            "subtotal": "281.0",
            "delivery_fee": "57.00",
            "total": "338.00",
        }

    def change_quantity(self, email: str, item_id: str, quantity: int) -> dict[str, Any]:
        self.added = [(email, item_id, quantity)]
        return self.get_cart(email)

    def remove_from_cart(self, email: str, item_id: str) -> dict[str, Any]:
        self.added = [added for added in self.added if added[1] != item_id]
        return self.get_cart(email)

    def clear_cart(self, email: str) -> dict[str, Any]:
        self.added = []
        return self.get_cart(email)

    def add_to_cart(self, email: str, restaurant_id: str, item_id: str, quantity: int) -> dict[str, Any]:
        if restaurant_id != "R01":
            raise ServiceError("no restaurant")
        self.added.append((email, item_id, quantity))
        return {"lines": [{"item_id": item_id, "name": "Lahmacun"}], "subtotal": "281.0"}

    def place_order(self, email: str) -> dict[str, Any]:
        cart = self.get_cart(email)
        if not cart["lines"]:
            raise ServiceError("Your cart is empty.")
        self.added = []
        return {
            **cart,
            "order_number": 1001,
            "status": "PLACED",
            "district": "Kadıköy",
            "street": "Moda 1",
            "payment_method": "cash on delivery",
        }


class FakeCatalogClient(CatalogClient):
    def __init__(self) -> None:
        self.filters: list[tuple[str | None, str | None]] = []
        self.restaurants: list[dict[str, Any]] = [
            {
                "id": "R01",
                "name": "Kebapçı Mehmet",
                "cuisine": "Turkish",
                "district": "Kadıköy",
                "min_basket": "150.0",
                "is_open": is_open,
            }
            for is_open in (True, False)
        ]
        self.menus: dict[str, list[dict[str, Any]]] = {
            "R01": [
                {"id": "R01-01", "name": "Lahmacun", "category": "Main", "price": "140.0", "available": True},
                {"id": "R01-05", "name": "Ayran", "category": "Drink", "price": "40.0", "available": False},
                {"id": "R01-08", "name": "Pide", "category": "Main", "price": "199.99", "available": True},
            ],
            "R02": [],
        }

    def list_restaurants(self, cuisine: str | None, district: str | None) -> list[dict[str, Any]]:
        self.filters.append((cuisine, district))
        return self.restaurants

    def get_menu(self, restaurant_id: str) -> list[dict[str, Any]]:
        if restaurant_id not in self.menus:
            raise ServiceError("There is no such restaurant.")
        return self.menus[restaurant_id]


@pytest.fixture
def catalog() -> FakeCatalogClient:
    return FakeCatalogClient()


@pytest.fixture
def ordering() -> FakeOrderingClient:
    return FakeOrderingClient()


@pytest.fixture
def session() -> Session:
    return Session()


@pytest.fixture
def run(
    session: Session,
    catalog: FakeCatalogClient,
    ordering: FakeOrderingClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Run:
    loop = CommandLoop(session, CustomerController(catalog, ordering, session))

    def type_lines(*lines: str) -> str:
        typed = iter(lines)

        def read(prompt: str = "") -> str:
            try:
                return next(typed)
            except StopIteration:
                raise EOFError from None

        monkeypatch.setattr("builtins.input", read)
        loop.run()
        return capsys.readouterr().out

    return type_lines


def test_register_logs_the_customer_in(run: Run, session: Session) -> None:
    assert "Welcome to FoodFlow, Ayşe" in run(*REGISTER)
    assert session.require(Role.CUSTOMER) == EMAIL


def test_registered_customer_can_log_out_and_in(run: Run, session: Session) -> None:
    assert "Welcome to FoodFlow, Ayşe" in run(*REGISTER, "logout", "whoami", "login", EMAIL)
    assert session.require(Role.CUSTOMER) == EMAIL


def test_refused_login_shows_the_message_and_the_client_continues(run: Run, session: Session) -> None:  # BR-9
    printed = run("login", "nobody@example.com", "login", "", "whoami")

    assert "not found" in printed
    assert "email address is required" in printed
    assert "You are not logged in." in printed
    assert session.role is None


@pytest.mark.parametrize(
    ("role", "commands"),
    [
        (None, {"register", "login", "restaurants", "menu"}),
        (Role.CUSTOMER, {"restaurants", "menu", "add", "cart", "order", "logout"}),
        (Role.OWNER, {"menu", "logout"}),
        (Role.COURIER, {"logout"}),
    ],
)
def test_each_role_has_only_its_own_commands(
    run: Run, session: Session, role: Role | None, commands: set[str]
) -> None:
    for command in ("register", "login", "restaurants", "menu", "add", "cart", "order", "logout", "whoami", "help"):
        session.log_out()
        if role is not None:
            session.log_in(role, "id")
        known = command in commands | {"whoami", "help"}
        assert ("Unknown command" not in run(command)) == known, command

    session.log_out()
    if role is not None:
        session.log_in(role, "id")
    listed = {line.split()[0] for line in run("help").splitlines() if " - " in line}
    assert listed == commands | {"whoami", "help", "exit"}


def test_restaurants_are_listed_open_or_closed(run: Run) -> None:  # UC2
    lines = [line.split() for line in run("restaurants").splitlines() if line.startswith("R01")]

    columns = ["R01", "Kebapçı", "Mehmet", "Turkish", "Kadıköy", "min.", "150.00", "TRY"]
    assert lines == [[*columns, "OPEN"], [*columns, "CLOSED"]]


@pytest.mark.parametrize(
    ("lines", "filters"),
    [
        (["restaurants"], (None, None)),
        (["restaurants --cuisine Turkish"], ("Turkish", None)),
        (["restaurants --district Kadıköy --cuisine Turkish"], ("Turkish", "Kadıköy")),
        (["restaurants -i", " Turkish ", ""], ("Turkish", "")),
    ],
)
def test_restaurant_filters(
    run: Run, catalog: FakeCatalogClient, lines: list[str], filters: tuple[str | None, str | None]
) -> None:  # UC3
    run(*lines)
    assert catalog.filters == [filters]


@pytest.mark.parametrize("arguments", ["Turkish", "--cuisine", "--name Roma", "--cuisine Turkish -i"])
def test_wrong_restaurant_arguments_show_the_usage(run: Run, catalog: FakeCatalogClient, arguments: str) -> None:
    assert "Usage: restaurants" in run(f"restaurants {arguments}")
    assert catalog.filters == []


def test_no_matching_restaurant(run: Run, catalog: FakeCatalogClient) -> None:
    catalog.restaurants = []
    assert "No restaurant matches" in run("restaurants --cuisine Klingon")


def test_menu_is_grouped_by_category(run: Run) -> None:  # UC4, BR-17
    lines = [line.split() for line in run("menu R01").splitlines()]

    start = lines.index(["[Main]"])
    assert lines[start : start + 6] == [
        ["[Main]"],
        ["R01-01", "Lahmacun", "140.00", "TRY"],
        ["R01-08", "Pide", "199.99", "TRY"],
        [],
        ["[Drink]"],
        ["R01-05", "Ayran", "40.00", "TRY", "UNAVAILABLE"],
    ]


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("menu", "Usage: menu <restaurantId>"),
        ("menu R01 R02", "Usage: menu <restaurantId>"),
        ("menu R99", "There is no such restaurant."),
        ("menu R02", "This menu is empty."),
    ],
)
def test_menu_that_cannot_be_shown(run: Run, line: str, message: str) -> None:
    assert message in run(line)


def test_add_item(run: Run, ordering: FakeOrderingClient) -> None:  # UC5
    assert "Added 2 x Lahmacun. Cart subtotal: 281.00 TRY" in run(*REGISTER, "add R01-01 2")
    assert ordering.added == [(EMAIL, "R01-01", 2)]


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("add R01-01", "Usage: add <itemId> <quantity>"),
        ("add R01-01 two", "must be a whole number"),
        ("add R99-01 2", "no restaurant"),
    ],
)
def test_item_that_cannot_be_added(run: Run, ordering: FakeOrderingClient, line: str, message: str) -> None:
    assert message in run(*REGISTER, line)
    assert ordering.added == []


def test_cart_shows_lines_and_totals(run: Run) -> None:  # UC5
    lines = [line.split() for line in run(*REGISTER, "add R01-01 2", "cart").splitlines()]

    start = lines.index(["Cart", "-", "Usta"])
    assert lines[start + 1 : start + 5] == [
        ["R01-01", "Lahmacun", "2", "x", "140.50", "=", "281.00", "TRY"],
        ["Subtotal", "281.00", "TRY"],
        ["Delivery", "fee", "57.00", "TRY"],
        ["Total", "338.00", "TRY"],
    ]


def test_empty_cart_and_wrong_cart_command(run: Run) -> None:
    printed = run(*REGISTER, "cart", "cart fly")

    assert "Your cart is empty." in printed
    assert "Usage: cart" in printed


@pytest.mark.parametrize(
    ("line", "message", "left"),
    [
        ("cart set R01-01 5", "Quantity updated. Cart subtotal: 281.00 TRY", [(EMAIL, "R01-01", 5)]),
        ("cart remove R01-01", "Item removed. Cart subtotal: 281.00 TRY", []),
        ("cart clear", "Your cart is now empty.", []),
        ("cart set R01-01 two", "must be a whole number", [(EMAIL, "R01-01", 2)]),
        ("cart set R01-01", "Usage: cart", [(EMAIL, "R01-01", 2)]),
        ("cart remove", "Usage: cart", [(EMAIL, "R01-01", 2)]),
        ("cart clear R01-01", "Usage: cart", [(EMAIL, "R01-01", 2)]),
    ],
)
def test_cart_changes(
    run: Run, ordering: FakeOrderingClient, line: str, message: str, left: list[tuple[str, str, int]]
) -> None:
    assert message in run(*REGISTER, "add R01-01 2", line)
    assert ordering.added == left


def test_order_shows_the_receipt_and_empties_the_cart(run: Run) -> None:  # UC6
    lines = [line.split() for line in run(*REGISTER, "add R01-01 2", "order", "cart").splitlines()]

    start = lines.index(["---", "RECEIPT:", "ORDER", "1001", "---"])
    assert lines[start + 1 : start + 10] == [
        ["Restaurant:", "Usta"],
        ["Deliver", "to:", "Moda", "1,", "Kadıköy"],
        ["R01-01", "Lahmacun", "2", "x", "140.50", "=", "281.00", "TRY"],
        ["Subtotal", "281.00", "TRY"],
        ["Delivery", "fee", "57.00", "TRY"],
        ["Total", "338.00", "TRY"],
        ["Payment:", "cash", "on", "delivery"],
        ["Status:", "PLACED"],
        ["Your", "cart", "is", "empty."],
    ]


def test_order_that_is_refused_shows_the_message(run: Run) -> None:  # BR-9
    printed = run(*REGISTER, "order", "order now", "whoami")

    assert "Your cart is empty." in printed
    assert "Usage: order" in printed
    assert "RECEIPT" not in printed
    assert "You are logged in" in printed


def test_commands_ignore_case_and_empty_lines(run: Run) -> None:
    assert "You are not logged in." in run("", "  ", "WHOAMI")


@pytest.mark.parametrize("command", ["exit", "quit"])
def test_exit(run: Run, command: str) -> None:
    printed = run(command, "whoami")

    assert "Goodbye!" in printed
    assert "not logged in" not in printed
