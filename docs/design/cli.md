# Commands of the console client

The client shows one prompt, `FoodFlow > `. Which commands work depends on who is logged in; `help` lists exactly those. A command of another role is as unknown as a misspelled one. The commands are the same as in Iteration 2.

The class design is in `../diagrams/dcd-cli.puml`, the requests behind the commands are in `api.md`.

## Screens

| Screen | Shown when | Leaves it |
|---|---|---|
| Start | Nobody is logged in | A successful `register`, `login`, `owner-login` or `courier-login` |
| Customer, Owner, Courier | That role is logged in | `logout`, back to Start |

To change the user, log out first: the login commands exist only on the Start screen. A successful `register` also logs the new customer in.

## Every screen

| Command | Does | Handled by |
|---|---|---|
| `whoami` | Shows who is logged in | `CommandLoop` |
| `help` | Lists the commands of this screen | `CommandLoop` |
| `exit`, `quit` | Closes the client | `CommandLoop` |

`logout` is on every screen except Start and is also handled by `CommandLoop`.

## Start

| Command | Does | Handled by |
|---|---|---|
| `register` | Asks for name, surname, email, district and street, then registers the customer (UC1) | `CustomerController.register` |
| `login` | Asks for the email of an existing customer (UC1) | `CustomerController.log_in` |
| `owner-login <restaurantId> <pin>` | Logs in as a restaurant owner (CO7) | `OwnerController.log_in` |
| `courier-login <courierId> <pin>` | Logs in as a courier (CO15) | `CourierController.log_in` |
| `restaurants [--cuisine <c>] [--district <d>]` | Lists or filters restaurants (UC2, UC3) | `CustomerController.list_restaurants` |
| `restaurants -i` | The same, but asks for the filters | `CustomerController.list_restaurants` |
| `menu <restaurantId>` | Shows a menu (UC4) | `CustomerController.show_menu` |

## Customer

`restaurants` and `menu` as on the Start screen, and:

| Command | Does | Handled by |
|---|---|---|
| `add <itemId> <quantity>` | Adds an item to the cart (UC5) | `CustomerController.add_item` |
| `cart` | Shows the cart (UC5) | `CustomerController.show_cart` |
| `cart set <itemId> <quantity>` | Changes a quantity (UC5) | `CustomerController.change_quantity` |
| `cart remove <itemId>` | Removes an item (UC5) | `CustomerController.remove_item` |
| `cart clear` | Empties the cart (UC5) | `CustomerController.clear_cart` |
| `order` | Places the order (UC6) | `CustomerController.place_order` |
| `list-orders` | Lists the customer's orders (UC13) | `CustomerController.show_orders` |
| `cancel <orderNo>` | Cancels a `PLACED` order (UC10) | `CustomerController.cancel_order` |

## Owner

`menu` as on the Start screen, and:

| Command | Does | Handled by |
|---|---|---|
| `add-item-to-menu <name> <category> <price>` | Adds a menu item; the name may have spaces (UC8) | `OwnerController.add_menu_item` |
| `change-price <itemId> <price>` | Changes a price (UC8) | `OwnerController.change_price` |
| `set-availability <itemId> <on\|off>` | Marks an item available or unavailable (UC8) | `OwnerController.set_available` |
| `list-orders` | Lists the restaurant's open orders (UC14) | `OwnerController.show_open_orders` |
| `list-orders --new` | Lists only the new, `PLACED` orders (UC9) | `OwnerController.show_new_orders` |
| `accept <orderNo> <minutes>` | Accepts an order (UC9) | `OwnerController.accept_order` |
| `reject <orderNo> <reason>` | Rejects an order; the reason may have spaces (UC9) | `OwnerController.reject_order` |
| `mark-ready <orderNo>`, `ready <orderNo>` | Marks an accepted order `READY` (UC9) | `OwnerController.mark_ready` |

## Courier

| Command | Does | Handled by |
|---|---|---|
| `online`, `offline` | Starts or stops taking orders (UC11) | `CourierController.go_online`, `go_offline` |
| `job` | Shows the current job (UC15) | `CourierController.show_job` |
| `pick-up <orderNo>` | Picks up a `READY` order (UC12) | `CourierController.pick_up` |
| `deliver <orderNo>` | Delivers the picked up order (UC12) | `CourierController.deliver` |

## Differences from Iteration 2

| Command | Why |
|---|---|
| `cancel <orderNo>` | UC10 had no command in the Java client. |
| `list-orders --new` | CO11 and UC14 are two operations of `OwnerController`; each needs a command. |

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | New document. | The commands of each role were not written down anywhere. |
