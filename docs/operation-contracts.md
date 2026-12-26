
# Operation Contracts

One contract for every system operation in the SSDs (`docs/diagrams/ssd-*.puml`). Postconditions describe the state after a **successful** operation: instances created or deleted, attributes modified, associations formed or broken. Refusals are the extensions of the use case and the `alt` frames of the SSD; a refused operation changes nothing. Every operation and every refusal is written to the log (F18), and every change is saved by the service that owns the data, so that it survives a restart (BR-18); this is not repeated in each contract.

Query operations (`viewCart`, `listNewOrders`, `viewCurrentJob`) change nothing; their contracts list only what is returned.

---

## Where each operation is handled

The console client turns each system operation into one HTTP request (`design/api.md`).

| Contract | Service and request | Other service involved |
|---|---|---|
| CO1 addItem | Ordering, `POST /customers/{email}/cart/items` | Catalog |
| CO2 changeQuantity | Ordering, `PATCH /customers/{email}/cart/items/{item_id}` | Catalog (prices for the answer) |
| CO3 removeItem | Ordering, `DELETE /customers/{email}/cart/items/{item_id}` | Catalog (prices for the answer) |
| CO4 clearCart | Ordering, `DELETE /customers/{email}/cart` | – |
| CO5 viewCart | Ordering, `GET /customers/{email}/cart` | Catalog |
| CO6 placeOrder | Ordering, `POST /customers/{email}/orders` | Catalog |
| CO7 identifyOwner | Catalog, `POST /owners/login` | – |
| CO8 addMenuItem | Catalog, `POST /restaurants/{restaurant_id}/menu` | – |
| CO9 changePrice, CO10 setAvailability | Catalog, `PATCH /restaurants/{restaurant_id}/menu/{item_id}` | – |
| CO11 listNewOrders | Ordering, `GET /restaurants/{restaurant_id}/orders?status=PLACED` | – |
| CO12 acceptOrder | Ordering, `POST /orders/{order_number}/accept` | Delivery |
| CO13 rejectOrder | Ordering, `POST /orders/{order_number}/reject` | – |
| CO14 markReady | Ordering, `POST /orders/{order_number}/ready` | – |
| CO15 identifyCourier | Delivery, `POST /couriers/login` | – |
| CO16 goOnline | Delivery, `POST /couriers/{courier_id}/online` | Ordering, if an order was waiting |
| CO17 goOffline | Delivery, `POST /couriers/{courier_id}/offline` | – |
| CO18 viewCurrentJob | Delivery, `GET /couriers/{courier_id}/job` | Ordering (status) |
| CO19 pickUp | Delivery, `POST /couriers/{courier_id}/pickup/{order_number}` | Ordering |
| CO20 deliver | Delivery, `POST /couriers/{courier_id}/deliver/{order_number}` | Ordering |

**For every contract with another service:** an extra precondition is that this service answers. If it does not, the operation is refused and nothing changes. The only exception is the assignment of a waiting order in CO16 and CO20: if it fails, going online or the delivery still succeeds and the order keeps waiting.

---

## UC5 — Manage Cart (F5)

### Contract CO1 — addItem

**Operation:** `addItem(menuItemId, quantity)`

**Cross references:** UC5 — Manage Cart (F5)

**Preconditions:**
- The Customer is identified.

**Postconditions:**
- If the cart had no line for the MenuItem `m` with `menuItemId`: a CartLine `cl` was created, `cl.quantity` became `quantity`, `cl` was associated with `m`, and `cl` was associated with the Customer's Cart (BR-3).
- If the cart already had a line `cl` for `m`: `cl.quantity` was increased by `quantity`, and it stays within 1–20 (BR-1, BR-3).
- If the cart was empty: the Cart was associated with the Restaurant of `m` (BR-2).
- `m` is available and its Restaurant is open at the current time (BR-10, BR-17).

### Contract CO2 — changeQuantity

**Operation:** `changeQuantity(menuItemId, newQuantity)`

**Cross references:** UC5 — Manage Cart (F5)

**Preconditions:**
- The Customer is identified.
- The cart has a CartLine `cl` for the MenuItem with `menuItemId`.

**Postconditions:**
- `cl.quantity` became `newQuantity`, which is within 1–20 (BR-1).

### Contract CO3 — removeItem

**Operation:** `removeItem(menuItemId)`

**Cross references:** UC5 — Manage Cart (F5)

**Preconditions:**
- The Customer is identified.
- The cart has a CartLine `cl` for the MenuItem with `menuItemId`.

**Postconditions:**
- `cl` was deleted, and its association with the Cart was broken.
- If `cl` was the last line: the association between the Cart and its Restaurant was broken.

### Contract CO4 — clearCart

**Operation:** `clearCart()`

**Cross references:** UC5 — Manage Cart (F5)

**Preconditions:**
- The Customer is identified.

**Postconditions:**
- Every CartLine of the Cart was deleted.
- The association between the Cart and its Restaurant was broken.

### Contract CO5 — viewCart

**Operation:** `viewCart()`

**Cross references:** UC5 — Manage Cart (F5)

**Preconditions:**
- The Customer is identified.

**Postconditions:**
- None (query). The cart lines with item, quantity and line total, the subtotal, the delivery fee and the total are returned (BR-5, BR-12).

---

## UC6 — Place Order (F6, F10, F15)

### Contract CO6 — placeOrder

**Operation:** `placeOrder()`

**Cross references:** UC6 — Place Order (F6, F10, F15)

**Preconditions:**
- The Customer is identified.
- The cart is not empty and a delivery address is available (BR-4).

**Postconditions:**
- An Order `o` was created.
- `o.orderNumber` became a unique number, greater than every earlier one (BR-6).
- `o.status` became `PLACED` (BR-6).
- `o` was associated with the Customer, with the Cart's Restaurant, with the delivery Address and with the cash PaymentMethod.
- For every CartLine of the Cart, an OrderLine `ol` was created and associated with `o` and with the line's MenuItem; `ol.quantity`, `ol.name` and the unit price were copied from the line and its MenuItem, so later menu changes do not change `o` (BR-7, BR-17).
- `o`'s delivery fee became 15.00 TL + 7.00 TL per started kilometre between the Restaurant's district and the delivery district, and it does not change later (BR-12).
- The restaurant was open, no item was unavailable, and the subtotal reached the minimum basket (BR-10, BR-11, BR-17).
- Every CartLine of the Cart was deleted, and the association between the Cart and its Restaurant was broken (BR-7).

---

## UC8 — Manage Menu (F8)

### Contract CO7 — identifyOwner

**Operation:** `identifyOwner(restaurantId, pin)`

**Cross references:** UC8 — Manage Menu (F8), UC9 — Process Order (F11, F13), UC14 — View Open Orders (F16)

**Preconditions:**
- None.

**Postconditions:**
- `pin` matched the PIN of the Owner of the Restaurant `r` with `restaurantId`.
- The Owner of `r` became the current user of the session in the console client.

### Contract CO8 — addMenuItem

**Operation:** `addMenuItem(name, category, price)`

**Cross references:** UC8 — Manage Menu (F8)

**Preconditions:**
- The Owner of Restaurant `r` is identified.

**Postconditions:**
- A MenuItem `m` was created with a new id of `r`.
- `m.name` became `name`, `m.category` became `category`, and its price became `price`, which is positive (BR-1).
- `m` became available.
- `m` was associated with `r`.

### Contract CO9 — changePrice

**Operation:** `changePrice(menuItemId, newPrice)`

**Cross references:** UC8 — Manage Menu (F8)

**Preconditions:**
- The Owner of Restaurant `r` is identified.
- `r` offers a MenuItem `m` with `menuItemId`.

**Postconditions:**
- The price of `m` became `newPrice`, which is positive (BR-1).
- Carts and future orders use the new price; Orders already placed keep their prices (BR-7, BR-17).

### Contract CO10 — setAvailability

**Operation:** `setAvailability(menuItemId, available)`

**Cross references:** UC8 — Manage Menu (F8)

**Preconditions:**
- The Owner of Restaurant `r` is identified.
- `r` offers a MenuItem `m` with `menuItemId`.

**Postconditions:**
- `m.available` became `available`.
- If `m` became unavailable: it can no longer be added to a cart, and a cart that contains it cannot be ordered until it is removed (BR-17).

---

## UC9 — Process Order (F11, F13)

### Contract CO11 — listNewOrders

**Operation:** `listNewOrders()`

**Cross references:** UC9 — Process Order (F11, F13)

**Preconditions:**
- The Owner of Restaurant `r` is identified.

**Postconditions:**
- None (query). The `PLACED` Orders of `r` are returned with order number, items, total and delivery district.

### Contract CO12 — acceptOrder

**Operation:** `acceptOrder(orderNumber, prepMinutes)`

**Cross references:** UC9 — Process Order (F11, F13)

**Preconditions:**
- The Owner of Restaurant `r` is identified.
- An Order `o` with `orderNumber` exists, is associated with `r`, and its status is `PLACED` (BR-13, BR-14).

**Postconditions:**
- `o.status` became `ACCEPTED` (BR-14).
- `o.prepMinutes` became `prepMinutes`, which is within 5–90 (BR-13).
- If an online Courier without a job existed: `o` was associated with the nearest such Courier `c`, measured from `c`'s current district to `r`'s district, a tie going to the lowest courier id; `c` now has `o` as its job (BR-15, BR-16).
- Otherwise: `o` was added to the end of the queue of waiting orders (BR-15).
- Ordering changed `o`; Delivery changed `c` or the queue. Ordering saved `o` only after Delivery had answered.

### Contract CO13 — rejectOrder

**Operation:** `rejectOrder(orderNumber, reason)`

**Cross references:** UC9 — Process Order (F11, F13)

**Preconditions:**
- The Owner of Restaurant `r` is identified.
- An Order `o` with `orderNumber` exists, is associated with `r`, and its status is `PLACED` (BR-13, BR-14).

**Postconditions:**
- `o.status` became `REJECTED`, which is final (BR-14).
- `o.rejectionReason` became `reason`, which is not empty (BR-13).

### Contract CO14 — markReady

**Operation:** `markReady(orderNumber)`

**Cross references:** UC9 — Process Order (F11, F13)

**Preconditions:**
- The Owner of Restaurant `r` is identified.
- An Order `o` with `orderNumber` exists, is associated with `r`, and its status is `ACCEPTED` (BR-14).

**Postconditions:**
- `o.status` became `READY` (BR-14).

---

## UC11 — Go Online/Offline (F12)

### Contract CO15 — identifyCourier

**Operation:** `identifyCourier(courierId, pin)`

**Cross references:** UC11 — Go Online/Offline (F12), UC12 — Deliver Order (F14), UC15 — View Current Job (F16)

**Preconditions:**
- None.

**Postconditions:**
- `pin` matched the PIN of the Courier `c` with `courierId`.
- `c` became the current user of the session in the console client.

### Contract CO16 — goOnline

**Operation:** `goOnline()`

**Cross references:** UC11 — Go Online/Offline (F12)

**Preconditions:**
- The Courier `c` is identified.

**Postconditions:**
- `c.online` became true.
- If an Order was waiting and `c` has no job: the waiting Order `o` that was accepted first was removed from the queue and associated with the nearest free online Courier, which may be `c`, by the rule of BR-15; that Courier now has `o` as its job (BR-15, BR-16).

### Contract CO17 — goOffline

**Operation:** `goOffline()`

**Cross references:** UC11 — Go Online/Offline (F12)

**Preconditions:**
- The Courier `c` is identified.
- `c` has no active job (BR-16).

**Postconditions:**
- `c.online` became false.

---

## UC12 — Deliver Order (F14)

### Contract CO18 — viewCurrentJob

**Operation:** `viewCurrentJob()`

**Cross references:** UC12 — Deliver Order (F14), UC15 — View Current Job (F16)

**Preconditions:**
- The Courier `c` is identified.

**Postconditions:**
- None (query). The Order that is `c`'s job is returned with order number, restaurant, delivery address and status, or the information that `c` has no job.

### Contract CO19 — pickUp

**Operation:** `pickUp(orderNumber)`

**Cross references:** UC12 — Deliver Order (F14)

**Preconditions:**
- The Courier `c` is identified.
- An Order `o` with `orderNumber` exists, `c` is its assigned Courier, and its status is `READY` (BR-14, BR-16).

**Postconditions:**
- `o.status` became `PICKED_UP` (BR-14). Delivery checked the courier, Ordering changed the status.

### Contract CO20 — deliver

**Operation:** `deliver(orderNumber)`

**Cross references:** UC12 — Deliver Order (F14)

**Preconditions:**
- The Courier `c` is identified.
- An Order `o` with `orderNumber` exists, `c` is its assigned Courier, and its status is `PICKED_UP` (BR-14, BR-16).

**Postconditions:**
- `o.status` became `DELIVERED`, which is final (BR-14). Ordering changed the status; the postconditions about couriers and the queue belong to Delivery.
- The job association between `c` and `o` was broken; `c` has no job (BR-16). `o` stays associated with `c` as its courier, so the customer can see who delivered it (F16).
- `c`'s current district became the delivery district of `o` (BR-15).
- If an Order was waiting: the waiting Order `w` that was accepted first was removed from the queue and associated with the nearest free online Courier, which may be `c`, by the rule of BR-15; that Courier now has `w` as its job (BR-15, BR-16).

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | Added the service, the HTTP request and the other service involved for every operation. | The operations are now handled by three services. |
| 3 | CO12, CO19 and CO20 say which service changes what, and what happens if the other one does not answer. | These operations change data in two services. |
| 3 | The system operations themselves did not change. | There are no new features in Iteration 3. |
