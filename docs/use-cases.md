
# Use-case model

Diagram: `diagrams/use-cases.puml`.

This document describes the use cases of FoodFlow. Iteration 3 adds no new use case; it changes which part of the system does the work. The brief use cases cover features F1–F16. F13 (automatic assignment) and F15 (distance-based fee) are steps the system performs inside UC9 and UC6, not use cases of their own. F17 (persistence) and F18 (logging) apply to every use case. Place Order, Process Order and Deliver Order are documented in fully dressed format; Manage Cart is kept in fully dressed format from Iteration 1.

Actors: **Customer** (identified by email), **Restaurant owner** (identified by restaurant id and PIN) and **Courier** (identified by courier id and PIN). One console client serves all three; to switch the user, log out and log in again (`design/cli.md`).

## Services behind the use cases

The actors see one system. This table shows which service handles each use case and which other service it asks.

| Use case | Handled by | Asks |
|---|---|---|
| UC1 Identify Customer | Ordering | – |
| UC2, UC3, UC4 Browse, filter, view menu | Catalog | – |
| UC5 Manage Cart, UC6 Place Order | Ordering | Catalog |
| UC8 Manage Menu | Catalog | – |
| UC9 Process Order | Ordering | Delivery (accept) |
| UC10 Cancel Order, UC13, UC14 View orders | Ordering | – |
| UC11 Go Online/Offline | Delivery | Ordering (if an order was waiting) |
| UC12 Deliver Order, UC15 View Current Job | Delivery | Ordering |

**In every use case:** if a service that is needed does not answer, the system says which part is not available, changes nothing, and the user can try again later.

## Brief use cases

### UC1 — Identify Customer (F1)

The Customer identifies themselves to use FoodFlow. A new Customer provides a name, a unique email address, and a delivery address consisting of a district and street. Alternatively, an existing Customer continues using their registered email address. The system identifies the Customer and allows them to continue. The system validates that the email address contains "@" and is not already registered when creating a new account. If the email is invalid or already in use, the system displays an appropriate message and allows the Customer to try again (BR-8, BR-9).

### UC2 — Browse Restaurants (F2, F9)

The Customer requests to browse the available restaurants. The system displays a list of restaurants with their cuisine types, districts, and whether each restaurant is open at the current time (BR-10). The Customer reviews the list and may select a restaurant to explore its menu.

### UC3 — Filter Restaurants (F3)

The Customer wants to find restaurants that match their preferences. The Customer specifies a cuisine type, a district, or both. The system displays restaurants matching the selected criteria. The Customer can review the results and choose a restaurant. If no restaurants match the selected filters, the system informs the Customer that no matching restaurants were found.

### UC4 — View Menu (F4)

The Customer selects a restaurant to view its menu. The system displays the restaurant's menu items grouped by category, including each item's name, price, and whether it is available (BR-17). The Customer reviews the menu and may select items to add to their cart.

### UC5 — Manage Cart (F5)

The Customer manages the items they intend to order. The Customer can add menu items with specified quantities, change quantities, remove items, and view the cart. Items can be added only while the restaurant is open (BR-10) and only if they are available (BR-17). The system maintains valid cart contents and displays line totals, subtotal, delivery fee, and overall total. The Customer reviews the cart before placing an order.

### UC6 — Place Order (F6, F10, F15)

The Customer requests to place an order using the items in their cart. The system checks that the cart is not empty, that a delivery address is available, that the restaurant is open (BR-10), that every item is still available (BR-17), and that the subtotal reaches the restaurant's minimum basket (BR-11). The system calculates the delivery fee from the distance between the restaurant's district and the delivery district (BR-12) and places the order using cash on delivery. The system creates an Order with a unique, increasing order number and the status `PLACED`, displays a receipt, and empties the cart.

### UC7 — View My Orders (F7)

Replaced by UC13 in Iteration 2. The number is kept so that older references stay valid.

### UC8 — Manage Menu (F8)

The Restaurant owner identifies themselves with the restaurant id and PIN. The owner adds a menu item with a name, category, and price, changes the price of an item, or marks an item available or unavailable. A price must be positive (BR-1). Menu changes affect only carts and future orders; an order that is already placed keeps its prices (BR-7, BR-17).

### UC9 — Process Order (F11, F13)

The Restaurant owner lists the restaurant's new orders, accepts one with a preparation time of 5–90 minutes or rejects it with a reason (BR-13), and later marks an accepted order `READY`. When an order is accepted, the system assigns it to the nearest free online courier, or the order waits until a courier is free (BR-15). The status changes only along the allowed transitions (BR-14).

### UC10 — Cancel Order (F11)

The Customer selects one of their orders and cancels it. The system cancels the order only while it is `PLACED`; otherwise it refuses and shows the current status (BR-13, BR-14).

### UC11 — Go Online/Offline (F12)

The Courier identifies themselves with the courier id and PIN and goes online or offline. When a courier goes online, the oldest waiting order, if any, is assigned to them (BR-15). A courier with an active job cannot go offline (BR-16).

### UC12 — Deliver Order (F14)

The Courier picks up a `READY` order that was assigned to them and later delivers it. Only the assigned courier can pick up and deliver the order, and pick-up requires `READY` (BR-14, BR-16). After the delivery the courier is in the delivery district and is free for the next waiting order (BR-15).

### UC13 — View My Orders (F16)

The Customer lists their orders with status, delivery fee, and courier.

### UC14 — View Open Orders (F16)

The Restaurant owner lists the restaurant's open orders, that is, orders that are not `REJECTED`, `CANCELLED`, or `DELIVERED`.

### UC15 — View Current Job (F16)

The Courier sees their current job, or that they have none.

## Fully dressed use cases

### UC6 — Place Order (F6, F10, F15)

| Section | Content |
|---|---|
| Scope | FoodFlow (the console client and the three services) |
| Level | User goal |
| Primary actor | Customer |
| Stakeholders and interests | **Customer:** Wants to place an accurate order and pay a fair delivery fee. **Restaurant owner:** Wants to receive only orders the restaurant can serve: while it is open, above its minimum basket, with available items. **FoodFlow:** Wants to record valid orders with accurate totals and keep them after a restart. |
| Preconditions | The Customer has been identified by the system. The cart contains items from one restaurant. |
| Success guarantee (postconditions) | A new Order exists with a unique, increasing order number and status `PLACED`. The Order records the purchased items, quantities, prices, delivery address, delivery fee, and final total; these do not change later (BR-7, BR-12). The Order is saved and survives a restart (BR-18). The operation is logged (F18). A receipt has been displayed, and the cart is empty. |
| Trigger | The Customer requests to place an order. |

**Main success scenario**

1. The Customer requests to place an order.
2. The system verifies that the cart is not empty, that a delivery address is available, that the restaurant is open at the current time (BR-10), and that every item in the cart is still available (BR-17).
3. The system calculates the order subtotal and verifies that it reaches the restaurant's minimum basket (BR-11).
4. The system calculates the delivery fee from the distance between the restaurant's district and the delivery district (BR-12), and the total as subtotal plus delivery fee (BR-5).
5. The system creates an Order containing the ordered items, quantities, prices, delivery address, delivery fee, and cash-on-delivery payment method.
6. The system assigns a unique, increasing order number and sets the Order status to `PLACED` (BR-6).
7. The system saves the Order and logs the operation (BR-18, F18).
8. The system displays the order receipt, including the order number, order details, delivery fee, and total amount.
9. The system empties the Customer's cart (BR-7).

**Extensions**

- **2a. The cart is empty (BR-4):**
  1. The system informs the Customer that an order requires at least one item.
  2. No Order is created.
  3. The Customer may return to Manage Cart.

- **2b. The Customer has no delivery address (BR-4):**
  1. The system informs the Customer that a delivery address is required.
  2. No Order is created.
  3. The Customer may provide an address and try again.

- **2c. The restaurant is closed at the current time (BR-10):**
  1. The system informs the Customer that the restaurant is closed.
  2. No Order is created, and the cart remains unchanged.

- **2d. An item in the cart has become unavailable (BR-17):**
  1. The system names the unavailable item and refuses to place the Order.
  2. No Order is created, and the cart remains unchanged.
  3. The Customer may remove the item from the cart and try again.

- **2e. Catalog does not answer, so the restaurant and the items cannot be checked:**
  1. The system informs the Customer that restaurant information is not available now.
  2. No Order is created, and the cart remains unchanged.

- **3a. The order subtotal is less than the restaurant's minimum basket (BR-11):**
  1. The system refuses to place the Order.
  2. The system shows the minimum basket and the current subtotal.
  3. The Customer may add items to their cart and try again.

- **3b. The order contains invalid pricing or quantity information (BR-1, BR-5):**
  1. The system refuses to place the Order.
  2. The system displays an appropriate error message.
  3. The Customer may correct the problem and try again.

- **7a. The Order cannot be saved:**
  1. The system reports the failure without terminating the application.
  2. No Order is created, and the cart remains unchanged.
  3. The Customer may try again.

**Special requirements**

- Cash on delivery is the only supported payment method.
- Delivery fee = 15.00 TL + 7.00 TL per started kilometre of the distance between the restaurant's district and the delivery district; inside one district the distance is the fixed same-district distance. The fee is fixed when the Order is placed (BR-12).
- Order total equals subtotal plus delivery fee (BR-5).
- All monetary amounts are displayed with two decimal places and `TL` (BR-5).
- Every Order has a unique, increasing order number (BR-6).
- Every new Order starts with the status `PLACED` (BR-6).
- Placing an Order empties the cart (BR-7).
- Later menu changes must not affect an existing Order's prices or total (BR-7, BR-17).
- Every operation and every refusal is written to the log (F18).
- Invalid input must not terminate the application (BR-9).

**Technology and data variations**

- The Customer interacts with the system through a console interface.
- Ordering asks Catalog for the restaurant, the menu and whether the restaurant is open. The distances come from Ordering's own copy of the districts.
- The current time comes from the system clock, or from the start time in `FOODFLOW_TIME`.
- Ordering saves the orders and restores them when it starts (BR-18).

**Frequency of occurrence**

Whenever a Customer completes a purchase.


---

### UC9 — Process Order (F11, F13)

| Section | Content |
|---|---|
| Scope | FoodFlow (the console client and the three services) |
| Level | User goal |
| Primary actor | Restaurant owner |
| Stakeholders and interests | **Restaurant owner:** Wants to accept only the orders the restaurant can prepare, and to tell how long preparation takes or why an order is rejected. **Customer:** Wants to see in their orders whether the order is accepted (with the preparation time) or rejected (with the reason). **Courier:** Wants to be assigned orders by the nearest-free-courier rule (BR-15) and to find them ready at pick-up. **FoodFlow:** Wants every status change to be valid and every accepted order to reach a courier. |
| Preconditions | The Restaurant owner has been identified. |
| Success guarantee (postconditions) | An accepted Order has status `ACCEPTED` and a preparation time, and it is assigned to a courier or waits for one (BR-15). A rejected Order has status `REJECTED` and a reason. An Order marked ready has status `READY`. Every change is saved (BR-18) and logged (F18). |
| Trigger | The Restaurant owner requests to see the restaurant's new orders. |

**Main success scenario**

1. The Restaurant owner requests the list of the restaurant's new orders.
2. The system lists the restaurant's `PLACED` orders with order number, items, total, and delivery district.
3. The Restaurant owner selects an order and accepts it with a preparation time.
4. The system verifies that the order is `PLACED` and that the preparation time is between 5 and 90 minutes (BR-13, BR-14).
5. The system sets the order status to `ACCEPTED` and records the preparation time.
6. The system assigns the order to the nearest online courier without a job, measured from the courier's current district to the restaurant's district; a tie goes to the lowest courier id (BR-15, BR-16).
7. The system saves the change, logs it, and shows the owner the status and the assigned courier.
8. When the food is prepared, the Restaurant owner marks the order `READY`.
9. The system verifies that the order is `ACCEPTED` (BR-14), sets the status to `READY`, saves the change, and logs it.

**Extensions**

- **2a. The restaurant has no new orders:**
  1. The system informs the owner that there are no new orders.
  2. The use case ends.

- **3a. The Restaurant owner rejects the order with a reason:**
  1. The system verifies that the reason is not empty and that the order is `PLACED` (BR-13, BR-14).
  2. The system sets the status to `REJECTED` and records the reason; `REJECTED` is final (BR-14).
  3. The system saves the change and logs it. The use case ends.

- **3a1a. The reason is empty (BR-13):**
  1. The system asks for a reason.
  2. The order remains unchanged.

- **3a1b. The order is no longer `PLACED`, for example the customer has cancelled it or it was already accepted (BR-13, BR-14):**
    1. The system refuses the rejection and shows the order's current status.
    2. The order remains unchanged.
    
- **3b. The selected order number does not exist or belongs to another restaurant:**
  1. The system reports that there is no such order.
  2. Nothing changes.

- **4a. The preparation time is outside 5–90 minutes (BR-13):**
  1. The system refuses and shows the allowed range.
  2. The order remains `PLACED`; the owner may try again.

- **4b. The order is no longer `PLACED`, for example the customer has cancelled it (BR-13, BR-14):**
  1. The system refuses and shows the current status.
  2. Nothing changes.

- **6a. No online courier is free (BR-15):**
  1. The order stays `ACCEPTED` and waits for a courier.
  2. The system tells the owner that the order waits for a courier.
  3. Waiting orders are assigned in the order in which they were accepted, as soon as a courier goes online (UC11) or delivers (UC12).

- **6b. Delivery does not answer:**
  1. The system refuses to accept the order and informs the owner that courier assignment is not available now.
  2. The order remains `PLACED`; the owner may accept it again later.

- **9a. The order is not `ACCEPTED` (BR-14):**
  1. The system refuses and shows the current status.
  2. Nothing changes.

- **9b. The order number does not exist or belongs to another restaurant:**
  1. The system reports that there is no such order.
  2. Nothing changes.

- **\*a. The owner provides invalid input (BR-9):**
  1. The system displays a clear error message.
  2. The application remains active.

**Special requirements**

- The status changes only along `PLACED → ACCEPTED → READY → PICKED_UP → DELIVERED`; `PLACED → REJECTED` and `PLACED → CANCELLED` are the only other transitions (BR-14).
- Time does not pass by itself for orders: the preparation time is recorded and shown, but the owner marks an order `READY` by hand.
- Every operation and every refusal is written to the log (F18).

**Technology and data variations**

- The owner identifies with the restaurant id and the owner PIN; Catalog checks them.
- Ordering owns the order; Delivery owns the couriers and the distances used to choose one.
- Each of the two services saves its own part and restores it when it starts (BR-18).

**Frequency of occurrence**

Whenever a new order arrives at a restaurant.


---

### UC12 — Deliver Order (F14)

| Section | Content |
|---|---|
| Scope | FoodFlow (the console client and the three services) |
| Level | User goal |
| Primary actor | Courier |
| Stakeholders and interests | **Courier:** Wants to know which order to pick up and to finish the job to get the next one. **Customer:** Wants to receive the order and to see that it is on the way. **Restaurant owner:** Wants to hand the order only to the assigned courier. **FoodFlow:** Wants only the assigned courier to change the order, and the courier's district to be correct for the next assignment. |
| Preconditions | The Courier has been identified and is online. An order is assigned to the Courier (an active job). |
| Success guarantee (postconditions) | The Order has status `DELIVERED`, which is final. The Courier has no job, and the Courier's current district is the delivery district (BR-15).  If orders are waiting, the oldest one is assigned to the nearest free online courier. Every change is saved (BR-18) and logged (F18). |
| Trigger | The Courier requests their current job. |

**Main success scenario**

1. The Courier requests their current job.
2. The system shows the assigned order: order number, restaurant, delivery address, and status.
3. The Courier reports that they picked up the order, giving its order number.
4. The system verifies that the Courier is the assigned courier and that the order is `READY` (BR-14, BR-16).
5. The system sets the status to `PICKED_UP`, saves the change, and logs it.
6. The Courier delivers the order and reports the delivery.
7. The system verifies that the Courier is the assigned courier and that the order is `PICKED_UP` (BR-14, BR-16).
8. The system sets the status to `DELIVERED`, frees the Courier, and sets the Courier's current district to the delivery district (BR-15).
9. The system assigns the oldest waiting order to the nearest free online courier (BR-15).
10. The system saves the changes, logs them, and confirms the delivery.

**Extensions**

- **1a. The Courier has no current job:**
  1. The system informs the Courier that they have no job.
  2. The use case ends.

- **2a, 5a, 8a. Ordering does not answer:**
  1. The system informs the Courier that the order cannot be read or changed now.
  2. Nothing changes; the Courier keeps the job and may try again.

- **4a. The order is not `READY` yet (BR-16):**
  1. The system refuses the pick-up and shows the current status.
  2. Nothing changes; the Courier may try again later.

- **4b. The Courier is not the assigned courier of the order (BR-16):**
  1. The system refuses the pick-up.
  2. Nothing changes.

- **7a. The order is not `PICKED_UP` (BR-14):**
  1. The system refuses the delivery and shows the current status.
  2. Nothing changes.

- **7b. The courier is not assigned to this order:**
  1. The system refuses the delivery and shows the current status.
  2. Nothing changes.

- **9a. No order is waiting:**
  1. Nothing is assigned; the Courier stays online and free.

- **9b. Ordering does not answer while the waiting order is assigned:**
  1. The delivery itself stays confirmed.
  2. The waiting order stays in the queue and is assigned the next time a courier becomes free.

- **\*a. The Courier provides invalid input (BR-9):**
  1. The system displays a clear error message.
  2. The application remains active.

**Special requirements**

- A courier has at most one active job; only the assigned courier can pick up and deliver an order (BR-16).
- `DELIVERED` is final (BR-14).
- Every operation and every refusal is written to the log (F18).

**Technology and data variations**

- The Courier identifies with the courier id and PIN; Delivery checks them.
- Delivery checks the courier (BR-16) and asks Ordering to change the order status (BR-14). Each service saves its own part (BR-18).

**Frequency of occurrence**

Once per delivered order.


---

### UC5 — Manage Cart (F5)

| Section | Content |
|---|---|
| Scope | FoodFlow (the console client and the three services) |
| Level | User goal |
| Primary actor | Customer |
| Stakeholders and interests | **Customer:** Wants to select items, modify quantities, and review costs. **Restaurant:** Wants valid items and quantities in orders. **FoodFlow:** Wants to maintain a cart that follows the business rules. |
| Preconditions | The Customer has been identified by the system. Restaurant and menu information is available in the system. |
| Success guarantee (postconditions) | The cart reflects the Customer's valid changes. Each menu item appears on only one cart line, all items belong to a single restaurant, and the displayed totals are accurate. |
| Trigger | The Customer requests to add, update, remove, or view cart items. |

**Main success scenario**

1. The Customer selects a menu item from a restaurant.
2. The Customer specifies the quantity to add.
3. The system validates the selected item and quantity.
4. The system adds the item to the cart.
5. The Customer requests to view the cart.
6. The system displays the cart items, quantities, and line totals.
7. The system calculates the subtotal, delivery fee, and overall total.
8. The Customer reviews the cart and may continue shopping or proceed to Place Order.

**Extensions**

- **\*a. The Customer wants to change an item's quantity:**
  1. The Customer selects an existing cart item and provides a new quantity.
  2. The system validates the quantity.
  3. The system updates the cart line and recalculates the totals.

- **\*a2a. The new quantity is outside the range 1–20 (BR-1):**
  1. The system rejects the quantity.
  2. The cart remains unchanged.
  3. The system explains the valid quantity range and allows another attempt.

- **\*b. The Customer wants to remove an item:**
  1. The Customer selects an existing cart item.
  2. The system removes the corresponding cart line.
  3. The system recalculates the totals.

- **\*c. The Customer wants to empty the cart:**
  1. The Customer requests to clear the cart.
  2. The system removes all cart lines.

- **3a. The requested quantity is outside the range 1–20 (BR-1):**
  1. The system rejects the quantity.
  2. The cart remains unchanged.
  3. The system explains the valid quantity range and allows another attempt.

- **3b. The item has an invalid price (BR-1):**
  1. The system rejects the item.
  2. The cart remains unchanged.
  3. The system displays an error message.

- **3c. The restaurant is closed at the current time (BR-10):**
  1. The system refuses to add the item.
  2. The system informs the Customer that the restaurant is closed.
  3. The cart remains unchanged.

- **3d. The selected item is unavailable (BR-17):**
  1. The system refuses to add the item.
  2. The system informs the Customer that the item is not available.
  3. The cart remains unchanged.

- **3e. The selected item belongs to a different restaurant (BR-2):**
  1. The system refuses to add the item.
  2. The system informs the Customer that the cart can contain items from only one restaurant.
  3. The Customer may empty the cart before adding items from another restaurant.

- **4a. The item already exists in the cart (BR-3):**
  1. The system increases the quantity of the existing cart line.
  2. The system does not create a duplicate line.
  3. The system recalculates the totals.

- **4a1. Increasing the existing quantity would exceed 20 (BR-1, BR-3):**
  1. The system rejects the addition.
  2. The existing quantity remains unchanged.
  3. The system displays an appropriate message.

- **\*d. The Customer requests to modify or remove an item that is not in the cart:**
  1. The system reports that the selected item is not present.
  2. The cart remains unchanged.

- **\*e. The Customer provides invalid input (BR-9):**
  1. The system displays a clear error message.
  2. The application remains active.
  3. The Customer may try again.

- **\*f. Catalog does not answer:**
  1. The system informs the Customer that restaurant information is not available now.
  2. The cart remains unchanged.

**Special requirements**

- Every menu item must have a positive price (BR-1).
- Each cart line must have a quantity between 1 and 20 (BR-1).
- A cart may contain items from only one restaurant (BR-2).
- Repeated additions of the same item increase its quantity rather than creating duplicate lines (BR-3).
- Only available items of an open restaurant can be added (BR-10, BR-17).
- The delivery fee shown in the cart depends on the distance between the restaurant's district and the Customer's district (BR-12).
- Cart total equals subtotal plus delivery fee (BR-5).
- All monetary amounts are displayed with two decimal places and `TL` (BR-5).
- Invalid input must not terminate the application (BR-9).

**Technology and data variations**

- Cart operations are performed through the console interface.
- Ordering asks Catalog for the restaurant and the menu, so the cart always shows the current prices (BR-17).
- Ordering saves the cart together with the Customer, so it also survives a restart.

**Frequency of occurrence**

Multiple times during a Customer's shopping session.

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | Added the table of services and the extensions for a service that does not answer (UC5 *f, UC6 2e, UC9 6b, UC12 2a/5a/8a and 9b). | One operation can now need two services. |
| 3 | The commands of the console client are in `design/cli.md`. | Each role has its own commands. |
| 3 | The cart is saved with the customer. | Ordering keeps no session in memory between requests. |
| 3 | Data files, `--time` and "the program" were replaced by the service that is responsible. | There is no single program any more. |
