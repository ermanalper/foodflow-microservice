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

    def register(self, customer: dict[str, str]) -> dict[str, Any]:
        if customer["email"] in self.customers:
            raise ServiceError("already registered")
        self.customers[customer["email"]] = customer
        return customer

    def get_customer(self, email: str) -> dict[str, Any]:
        if email not in self.customers:
            raise ServiceError("not found")
        return self.customers[email]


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

    def list_restaurants(self, cuisine: str | None, district: str | None) -> list[dict[str, Any]]:
        self.filters.append((cuisine, district))
        return self.restaurants


@pytest.fixture
def catalog() -> FakeCatalogClient:
    return FakeCatalogClient()


@pytest.fixture
def session() -> Session:
    return Session()


@pytest.fixture
def run(
    session: Session, catalog: FakeCatalogClient, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Run:
    loop = CommandLoop(session, CustomerController(catalog, FakeOrderingClient(), session))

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
        (None, {"register", "login", "restaurants"}),
        (Role.CUSTOMER, {"restaurants", "logout"}),
        (Role.OWNER, {"logout"}),
        (Role.COURIER, {"logout"}),
    ],
)
def test_each_role_has_only_its_own_commands(
    run: Run, session: Session, role: Role | None, commands: set[str]
) -> None:
    for command in ("register", "login", "restaurants", "logout", "whoami", "help"):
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


def test_commands_ignore_case_and_empty_lines(run: Run) -> None:
    assert "You are not logged in." in run("", "  ", "WHOAMI")


@pytest.mark.parametrize("command", ["exit", "quit"])
def test_exit(run: Run, command: str) -> None:
    printed = run(command, "whoami")

    assert "Goodbye!" in printed
    assert "not logged in" not in printed
