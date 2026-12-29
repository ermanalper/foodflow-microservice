from controllers.courier_controller import CourierController
from controllers.customer_controller import CustomerController
from controllers.owner_controller import OwnerController
from errors import NotLoggedInError, ServiceError
from session import Role, Session

LOGOUT = ("logout", "Logout")
RESTAURANTS = [
    ("restaurants [--cuisine <c>] [--district <d>]", "List or filter restaurants"),
    ("restaurants -i", "Filter restaurants interactively"),
]
MENU = ("menu <restaurantId>", "Show the menu of a restaurant")
ADD = ("add <itemId> <quantity>", "Add an item to the cart")
CART = [
    ("cart", "Show the cart"),
    ("cart set <itemId> <quantity>", "Change the quantity of an item"),
    ("cart remove <itemId>", "Remove an item from the cart"),
    ("cart clear", "Empty the cart"),
]
OWNER_LOGIN = ("owner-login <restaurantId> <pin>", "Login as a restaurant owner")
ADD_MENU_ITEM = ("add-item-to-menu <name> <category> <price>", "Add an item to your menu")
CHANGE_PRICE = ("change-price <itemId> <price>", "Change the price of an item")
SET_AVAILABILITY = ("set-availability <itemId> <on|off>", "Mark an item available or unavailable")

ORDER = ("order", "Place the order, cash on delivery")
LIST_ORDERS = ("list-orders", "Show your orders")
LIST_OPEN_ORDERS = ("list-orders", "Show open orders")
LIST_NEW_ORDERS = ("list-orders --new", "Show new orders")
ACCEPT = ("accept <orderNo> <minutes>", "Accept an order")
REJECT = ("reject <orderNo> <reason>", "Reject an order")
MARK_READY = ("mark-ready <orderNo>", "Mark an order ready")
READY = ("ready <orderNo>", "Mark an order ready")
CANCEL = ("cancel <orderNo>", "Cancel an order")

COURIER_LOGIN = ("courier-login <courierId> <pin>", "Login as a courier")
ONLINE = ("online", "Start taking orders")
OFFLINE = ("offline", "Stop taking orders")
JOB = ("job", "Show your current job")
PICK_UP = ("pick-up <orderNo>", "Pick up a ready order")
DELIVER = ("deliver <orderNo>", "Deliver the picked up order")
# docs/design/cli.md: usage and description of the commands on each screen; None is the start screen.
# A command that is not here is unknown on that screen, so a new command needs a line here and a case in _handle.
SCREENS: dict[Role | None, list[tuple[str, str]]] = {
    None: [
        ("register", "Register a new customer interactively"),
        ("login", "Login as a customer with an existing email"),
        OWNER_LOGIN,
        COURIER_LOGIN,
        *RESTAURANTS,
        MENU,
    ],

    Role.CUSTOMER: [
        *RESTAURANTS,
        MENU,
        ADD,
        *CART,
        ORDER,
        LIST_ORDERS,
        CANCEL,
        LOGOUT
    ],

    Role.OWNER: [
        MENU,
        ADD_MENU_ITEM,
        CHANGE_PRICE,
        SET_AVAILABILITY,
        LIST_OPEN_ORDERS,
        LIST_NEW_ORDERS,
        ACCEPT,
        REJECT,
        MARK_READY,
        READY,
        LOGOUT
    ],
    Role.COURIER: [ONLINE, OFFLINE, JOB, PICK_UP, DELIVER, LOGOUT],
}
EVERY_SCREEN = [
    ("whoami", "Show who is logged in"),
    ("help", "Show these commands"),
    ("exit", "Close application"),
]


class CommandLoop:
    def __init__(
        self, session: Session, customer: CustomerController, owner: OwnerController, courier: CourierController
    ) -> None:
        self._session = session
        self._customer = customer
        self._owner = owner
        self._courier = courier

    def run(self) -> None:
        print("Welcome to FoodFlow! Type 'help' for available commands.")
        try:
            while True:
                line = input("FoodFlow > ").strip()
                if line.lower() in ("exit", "quit"):
                    break
                if line:
                    self._handle(line)
        except (EOFError, KeyboardInterrupt):  # end of the input, Ctrl+C
            print()
        print("Goodbye!")

    def _handle(self, line: str) -> None:
        typed, *args = line.split()
        command = typed.lower()
        available = {usage.split()[0] for usage, _ in self._screen()}
        try:
            match command if command in available else "":
                case "register":
                    self._customer.register()
                case "login":
                    self._customer.log_in()
                case "restaurants":
                    self._list_restaurants(args)
                case "menu":
                    if len(args) == 1:
                        self._customer.show_menu(args[0])
                    else:
                        print(f"Usage: {MENU[0]}")
                case "add":
                    if len(args) == 2:
                        self._customer.add_item(args[0], args[1])
                    else:
                        print(f"Usage: {ADD[0]}")
                case "cart":
                    self._cart(args)
                case "owner-login":
                    if len(args) == 2:
                        self._owner.log_in(args[0], args[1])
                    else:
                        print(f"Usage: {OWNER_LOGIN[0]}")
                case "add-item-to-menu":
                    if len(args) >= 3:
                        self._owner.add_menu_item(" ".join(args[:-2]), args[-2], args[-1])
                    else:
                        print(f"Usage: {ADD_MENU_ITEM[0]}")
                case "change-price":
                    if len(args) == 2:
                        self._owner.change_price(args[0], args[1])
                    else:
                        print(f"Usage: {CHANGE_PRICE[0]}")
                case "set-availability":
                    if len(args) == 2:
                        self._owner.set_available(args[0], args[1])
                    else:
                        print(f"Usage: {SET_AVAILABILITY[0]}")
                case "order":
                    if args:
                        print(f"Usage: {ORDER[0]}")
                    else:
                        self._customer.place_order()
                case "list-orders":
                    if self._session.role == Role.OWNER:
                        if args == ["--new"]:
                            self._owner.show_new_orders()
                        elif not args:
                            self._owner.show_open_orders()
                        else:
                            print("Usage: list-orders [--new]")
                    else:
                        if args:
                            print(f"Usage: {LIST_ORDERS[0]}")
                        else:
                            self._customer.show_orders()
                case "accept":
                    if len(args) == 2:
                        self._owner.accept_order(args[0], args[1])
                    else:
                        print(f"Usage: {ACCEPT[0]}")

                case "reject":
                    if len(args) >= 2:
                        self._owner.reject_order(
                            args[0], " ".join(args[1:])
                        )
                    else:
                        print(f"Usage: {REJECT[0]}")

                case "mark-ready" | "ready":
                    if len(args) == 1:
                        self._owner.mark_ready(args[0])
                    else:
                        print(f"Usage: {MARK_READY[0]}")

                case "cancel":
                    if len(args) == 1:
                        self._customer.cancel_order(args[0])
                    else:
                        print(f"Usage: {CANCEL[0]}")
                case "courier-login":
                    if len(args) == 2:
                        self._courier.log_in(args[0], args[1])
                    else:
                        print(f"Usage: {COURIER_LOGIN[0]}")
                case "online":
                    if args:
                        print(f"Usage: {ONLINE[0]}")
                    else:
                        self._courier.go_online()
                case "offline":
                    if args:
                        print(f"Usage: {OFFLINE[0]}")
                    else:
                        self._courier.go_offline()
                case "job":
                    if args:
                        print(f"Usage: {JOB[0]}")
                    else:
                        self._courier.show_job()
                case "pick-up":
                    if len(args) == 1:
                        self._courier.pick_up(args[0])
                    else:
                        print(f"Usage: {PICK_UP[0]}")
                case "deliver":
                    if len(args) == 1:
                        self._courier.deliver(args[0])
                    else:
                        print(f"Usage: {DELIVER[0]}")
                case "logout":
                    self._session.log_out()
                    print("Logged out successfully.")
                case "whoami":
                    self._who_am_i()
                case "help":
                    self._help()
                case _:
                    print(f"Unknown command: '{typed}'. Type 'help' for commands.")
        except (ServiceError, NotLoggedInError) as error:
            print(error.message)

    def _list_restaurants(self, args: list[str]) -> None:
        if args == ["-i"]:
            filters = {
                "--cuisine": input("Cuisine (press Enter for all): ").strip(),
                "--district": input("District (press Enter for all): ").strip(),
            }
        else:
            filters = dict(zip(args[::2], args[1::2]))
            if len(args) % 2 or not filters.keys() <= {"--cuisine", "--district"}:
                print(f"Usage: {RESTAURANTS[0][0]}")
                return
        self._customer.list_restaurants(filters.get("--cuisine"), filters.get("--district"))

    def _cart(self, args: list[str]) -> None:
        match args:
            case []:
                self._customer.show_cart()
            case ["set", item_id, quantity]:
                self._customer.change_quantity(item_id, quantity)
            case ["remove", item_id]:
                self._customer.remove_item(item_id)
            case ["clear"]:
                self._customer.clear_cart()
            case _:
                print("Usage: " + " | ".join(usage for usage, _ in CART))

    def _screen(self) -> list[tuple[str, str]]:
        return SCREENS[self._session.role] + EVERY_SCREEN

    def _help(self) -> None:
        print("Available Commands:")
        for usage, description in self._screen():
            print(f"  {usage:<48} - {description}")

    def _who_am_i(self) -> None:
        if self._session.role is None:
            print("You are not logged in.")
        else:
            print(f"You are logged in as a {self._session.role.value} ({self._session.user_id}).")
