from collections.abc import Callable
from typing import Any

import pytest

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


@pytest.fixture
def session() -> Session:
    return Session()


@pytest.fixture
def run(session: Session, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Run:
    loop = CommandLoop(session, CustomerController(FakeOrderingClient(), session))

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
        (None, {"register", "login"}),
        (Role.CUSTOMER, {"logout"}),
        (Role.OWNER, {"logout"}),
        (Role.COURIER, {"logout"}),
    ],
)
def test_each_role_has_only_its_own_commands(
    run: Run, session: Session, role: Role | None, commands: set[str]
) -> None:
    for command in ("register", "login", "logout", "whoami", "help"):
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


def test_commands_ignore_case_and_empty_lines(run: Run) -> None:
    assert "You are not logged in." in run("", "  ", "WHOAMI")


@pytest.mark.parametrize("command", ["exit", "quit"])
def test_exit(run: Run, command: str) -> None:
    printed = run(command, "whoami")

    assert "Goodbye!" in printed
    assert "not logged in" not in printed
