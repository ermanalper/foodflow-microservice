from collections.abc import Callable
from typing import Any

import pytest

from clients.catalog_client import CatalogClient
from clients.delivery_client import DeliveryClient
from clients.ordering_client import OrderingClient
from command_loop import CommandLoop
from controllers.courier_controller import CourierController
from controllers.customer_controller import CustomerController
from controllers.owner_controller import OwnerController
from errors import ServiceError
from session import Role, Session

EMAIL = "ayse@example.com"
REGISTER = ["register", "Ayşe", "Yılmaz", EMAIL, "Kadıköy", "Moda 1"]

Run = Callable[..., str]


class FakeOrderingClient(OrderingClient):
    def __init__(self) -> None:
        self.customers: dict[str, dict[str, str]] = {}
        self.added: list[tuple[str, str, int]] = []
        self.orders: dict[str, list[dict[str, Any]]] = {}
        self.order_actions = []

    def list_customer_orders(self, email: str) -> list[dict[str, Any]]:
        return self.orders.get(email, [])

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

    def list_restaurant_orders(self, restaurant_id, status=None):
        self.order_actions.append(("list", restaurant_id, status))
        return []

    def accept(self, restaurant_id, order_number, prep_minutes):
        self.order_actions.append(
            ("accept", restaurant_id, order_number, prep_minutes)
        )
        return {
            "status": "ACCEPTED",
            "courier_name": "Ahmet"
        }

    def reject(self, restaurant_id, order_number, reason):
        self.order_actions.append(
            ("reject", restaurant_id, order_number, reason)
        )
        return {"status": "REJECTED"}

    def mark_ready(self, restaurant_id, order_number):
        self.order_actions.append(
            ("ready", restaurant_id, order_number)
        )
        return {"status": "READY"}

    def cancel(self, email, order_number):
        self.order_actions.append(
            ("cancel", email, order_number)
        )
        return {"status": "CANCELLED"}


class FakeCatalogClient(CatalogClient):
    def __init__(self) -> None:
        self.filters: list[tuple[str | None, str | None]] = []
        self.added_items: list[tuple[str, str, str, str]] = []
        self.updated_items: list[tuple[str, str, dict[str, Any]]] = []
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

    def login_owner(self, restaurant_id: str, pin: str) -> str:
        if (restaurant_id, pin) != ("R01", "1111"):
            raise ServiceError("Wrong restaurant id or PIN.")
        return restaurant_id

    def add_menu_item(self, restaurant_id: str, name: str, category: str, price: str) -> dict[str, Any]:
        self.added_items.append((restaurant_id, name, category, price))
        return {"id": f"{restaurant_id}-09", "name": name, "category": category, "price": price, "available": True}

    def update_menu_item(self, restaurant_id: str, item_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        self.updated_items.append((restaurant_id, item_id, changes))
        return {
            "id": item_id,
            "price": changes.get("price", "140.0"),
            "available": changes.get("available", True),
        }


class FakeDeliveryClient(DeliveryClient):
    def __init__(self) -> None:
        self.active_order_number: int | None = None
        self.actions: list[tuple[str, str]] = []

    def login(self, courier_id: str, pin: str) -> str:
        if (courier_id, pin) != ("C01", "1111"):
            raise ServiceError("Wrong courier id or PIN.")
        return courier_id

    def go_online(self, courier_id: str) -> dict[str, Any]:
        self.actions.append(("online", courier_id))
        return {"online": True, "district": "Kadıköy", "active_order_number": self.active_order_number}

    def go_offline(self, courier_id: str) -> dict[str, Any]:
        if self.active_order_number is not None:
            raise ServiceError("You cannot go offline before you deliver order 1001.")
        self.actions.append(("offline", courier_id))
        return {"online": False, "district": "Kadıköy", "active_order_number": None}

    def pick_up(self, courier_id: str, order_number: int) -> dict[str, Any]:
        if order_number != 1001:
            raise ServiceError(f"Order {order_number} is not assigned to you.")
        self.actions.append(("pick-up", courier_id))
        return {"online": True, "district": "Kadıköy", "active_order_number": order_number}

    def deliver(self, courier_id: str, order_number: int) -> dict[str, Any]:
        self.actions.append(("deliver", courier_id))
        return {"online": True, "district": "Üsküdar", "active_order_number": 1002}

    def get_job(self, courier_id: str) -> dict[str, Any] | None:
        self.actions.append(("job", courier_id))

        if self.active_order_number is None:
            return None

        return {
            "order_number": self.active_order_number,
            "order_status": "READY",
            "restaurant_name": "Kebapçı Mehmet",
            "delivery_district": "Üsküdar",
            "delivery_street": "Çarşı Cad. 5",
        }

@pytest.fixture
def catalog() -> FakeCatalogClient:
    return FakeCatalogClient()


@pytest.fixture
def ordering() -> FakeOrderingClient:
    return FakeOrderingClient()


@pytest.fixture
def delivery() -> FakeDeliveryClient:
    return FakeDeliveryClient()


@pytest.fixture
def session() -> Session:
    return Session()


@pytest.fixture
def run(
    session: Session,
    catalog: FakeCatalogClient,
    ordering: FakeOrderingClient,
    delivery: FakeDeliveryClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Run:
    loop = CommandLoop(
        session,
        CustomerController(catalog, ordering, session),
        OwnerController(catalog, ordering, session),
        CourierController(delivery, session),
    )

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
        (None, {"register", "login", "owner-login", "courier-login", "restaurants", "menu"}),
        (Role.CUSTOMER, {
            "restaurants", "menu", "add", "cart",
            "order", "list-orders", "cancel", "logout"
        }),
        (Role.OWNER, {
            "menu", "add-item-to-menu", "change-price",
            "set-availability", "list-orders", "accept",
            "reject", "mark-ready", "ready", "logout"
        }),
        (Role.COURIER, {"online", "offline", "job", "pick-up", "deliver", "logout"}),
    ],
)
def test_each_role_has_only_its_own_commands(
    run: Run, session: Session, role: Role | None, commands: set[str]
) -> None:
    for command in (
        "register",
        "login",
        "owner-login",
        "restaurants",
        "menu",
        "add",
        "cart",
        "order",
        "add-item-to-menu",
        "change-price",
        "set-availability",
        "logout",
        "whoami",
        "help",
        "list-orders",
        "accept",
        "reject",
        "mark-ready",
        "ready",
        "cancel",
        "courier-login",
        "online",
        "offline",
        "pick-up",
        "deliver",
        "job",
    ):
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


def test_owner_login_and_refused_login(run: Run, session: Session) -> None:  # CO7, BR-9
    assert "Wrong restaurant id or PIN." in run("owner-login R01 0000")
    assert session.role is None

    assert "logged in as the owner of restaurant R01" in run("owner-login R01 1111")
    assert session.require(Role.OWNER) == "R01"


def test_owner_adds_multi_word_menu_item(run: Run, catalog: FakeCatalogClient) -> None:  # CO8
    printed = run("owner-login R01 1111", "add-item-to-menu Adana Kebap Main 249.90")

    assert "Added R01-09 Adana Kebap (Main, 249.90 TRY)." in printed
    assert catalog.added_items == [("R01", "Adana Kebap", "Main", "249.90")]


def test_owner_changes_price_and_availability(run: Run, catalog: FakeCatalogClient) -> None:  # CO9, CO10
    printed = run("owner-login R01 1111", "change-price R01-01 175", "set-availability R01-04 off")

    assert "Updated R01-01 price to 175.00 TRY." in printed
    assert "Updated R01-04: unavailable." in printed
    assert catalog.updated_items == [
        ("R01", "R01-01", {"price": "175"}),
        ("R01", "R01-04", {"available": False}),
    ]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("add-item-to-menu Kunefe 180", "Usage: add-item-to-menu"),
        ("add-item-to-menu Kunefe Dessert abc", "Price must be a number"),
        ("change-price R01-01", "Usage: change-price"),
        ("change-price R01-01 NaN", "Price must be a number"),
        ("set-availability R01-01 maybe", "Availability must be on or off."),
    ],
)
def test_owner_invalid_input_does_not_call_catalog(
    run: Run, catalog: FakeCatalogClient, command: str, expected: str
) -> None:  # BR-9
    assert expected in run("owner-login R01 1111", command)
    assert catalog.added_items == []
    assert catalog.updated_items == []

def test_customer_has_no_orders(run: Run) -> None:
    assert "You have no orders." in run(*REGISTER, "list-orders")


@pytest.mark.parametrize(
    ("courier_id", "courier_name", "expected"),
    [
        (None, None, "Courier: Not assigned"),
        ("C01", "Ali", "Courier: Ali (C01)"),
    ],
)
def test_customer_lists_orders(
        run: Run,
        ordering: FakeOrderingClient,
        courier_id: str | None,
        courier_name: str | None,
        expected: str,
) -> None:
    ordering.orders[EMAIL] = [
        {
            "order_number": 1001,
            "restaurant_name": "Usta",
            "status": "PLACED",
            "subtotal": "281.00",
            "delivery_fee": "57.00",
            "total": "338.00",
            "courier_id": courier_id,
            "courier_name": courier_name,
        }
    ]

    printed = run(*REGISTER, "list-orders")

    assert "Order: 1001" in printed
    assert "Status: PLACED" in printed
    assert "Total: 338.00 TRY" in printed
    assert expected in printed

def test_owner_lists_new_orders(run, ordering):
    printed = run("owner-login R01 1111", "list-orders --new")

    assert "No new orders." in printed
    assert ordering.order_actions == [("list", "R01", "PLACED")]


def test_owner_lists_open_orders(run, ordering):
    printed = run("owner-login R01 1111", "list-orders")

    assert "No open orders." in printed
    assert ordering.order_actions == [("list", "R01", None)]


def test_owner_accepts_order(run, ordering):
    printed = run("owner-login R01 1111", "accept 1001 25")

    assert "ACCEPTED" in printed
    assert "Ahmet" in printed
    assert ordering.order_actions == [
        ("accept", "R01", 1001, 25)
    ]


def test_owner_rejects_order(run, ordering):
    printed = run("owner-login R01 1111", "reject 1001 Out of stock")

    assert "REJECTED" in printed
    assert ordering.order_actions == [
        ("reject", "R01", 1001, "Out of stock")
    ]


@pytest.mark.parametrize("command", ["mark-ready", "ready"])
def test_owner_marks_order_ready(run, ordering, command):
    printed = run("owner-login R01 1111", f"{command} 1001")

    assert "READY" in printed
    assert ordering.order_actions == [
        ("ready", "R01", 1001)
    ]


def test_customer_cancels_order(run, ordering):
    printed = run(*REGISTER, "cancel 1001")

    assert "CANCELLED" in printed
    assert ordering.order_actions == [
        ("cancel", EMAIL, 1001)
    ]


def test_customer_cannot_accept_order(run, ordering):
    printed = run(*REGISTER, "accept 1001 25")

    assert "Unknown command" in printed
    assert ordering.order_actions == []


def test_owner_cannot_cancel_order(run, ordering):
    printed = run("owner-login R01 1111", "cancel 1001")

    assert "Unknown command" in printed
    assert ordering.order_actions == []


def test_courier_logs_in_and_goes_online_and_offline(
    run: Run, session: Session, delivery: FakeDeliveryClient
) -> None:  # UC11
    printed = run("courier-login C01 1111", "whoami", "online", "offline")

    assert "logged in as courier C01" in printed
    assert "You are logged in as a courier (C01)." in printed
    assert "You are online in Kadıköy." in printed
    assert "You are offline." in printed
    assert delivery.actions == [("online", "C01"), ("offline", "C01")]
    assert session.require(Role.COURIER) == "C01"


def test_courier_with_a_wrong_pin_stays_logged_out(run: Run, session: Session) -> None:  # BR-9
    printed = run("courier-login C01 9999", "courier-login C01", "online")

    assert "Wrong courier id or PIN." in printed
    assert "Usage: courier-login <courierId> <pin>" in printed
    assert "Unknown command: 'online'" in printed
    assert session.role is None


def test_courier_with_a_job_sees_it_and_cannot_go_offline(run: Run, delivery: FakeDeliveryClient) -> None:  # BR-16
    delivery.active_order_number = 1001

    printed = run("courier-login C01 1111", "online", "offline")

    assert "Your current order: 1001" in printed
    assert "You cannot go offline before you deliver order 1001." in printed
    assert "You are offline." not in printed


def test_courier_picks_up_delivers_and_sees_the_next_order(run: Run, delivery: FakeDeliveryClient) -> None:  # UC12
    printed = run("courier-login C01 1111", "pick-up 1001", "deliver 1001")

    assert "Order 1001: PICKED_UP" in printed
    assert "Order 1001: DELIVERED" in printed
    assert "You are now in Üsküdar." in printed
    assert "Your current order: 1002" in printed
    assert delivery.actions == [("pick-up", "C01"), ("deliver", "C01")]


def test_refused_or_wrong_pick_up_shows_the_reason(run: Run, delivery: FakeDeliveryClient) -> None:  # BR-9, BR-16
    printed = run("courier-login C01 1111", "pick-up 1002", "pick-up abc", "pick-up", "deliver")

    assert "Order 1002 is not assigned to you." in printed
    assert "PICKED_UP" not in printed
    assert "Order number must be an integer." in printed
    assert "Usage: pick-up <orderNo>" in printed
    assert "Usage: deliver <orderNo>" in printed
    assert delivery.actions == []

def test_courier_views_current_job(run, delivery):
    delivery.active_order_number = 1001

    printed = run("courier-login C01 1111", "job")

    assert "Order: 1001" in printed
    assert "Status: READY" in printed
    assert "Restaurant: Kebapçı Mehmet" in printed
    assert "Çarşı Cad. 5, Üsküdar" in printed
    assert delivery.actions == [("job", "C01")]


def test_courier_has_no_active_job(run):
    printed = run("courier-login C01 1111", "job")

    assert "You have no active job." in printed


def test_job_command_invalid_arguments(run, delivery):
    printed = run("courier-login C01 1111", "job 1001")

    assert "Usage: job" in printed
    assert delivery.actions == []


def test_job_service_unavailable(run, monkeypatch):
    def fail(self, courier_id):
        raise ServiceError("Service unavailable.")

    monkeypatch.setattr(FakeDeliveryClient, "get_job", fail)

    printed = run("courier-login C01 1111", "job")

    assert "Service unavailable." in printed