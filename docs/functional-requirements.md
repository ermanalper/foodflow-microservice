
# Functional requirements

This document lists what FoodFlow must do. Every feature (F1–F18) and every business rule (BR-1 … BR-18) is traced to the use cases in `use-cases.md`, so that nothing is left without an owner and no use case is left without a reason. Quality requirements (FURPS+) are in `supplementary-spec.md`.

Every feature and rule has one owner service; if another service needs the result, it asks the owner over HTTP (`design/architecture.md`, `design/api.md`).

Sources: the briefs of Iterations 1, 2 and 3, `vision.md` (scope) and `use-cases.md` (use case numbers).

## 1. Features

| ID | Requirement | Priority | Use case(s) | Iteration | Owner service |
|---|---|---|---|---|---|
| F1 | The Customer identifies themselves: a new Customer registers with a name, a unique email and a delivery address (district and street); an existing Customer continues with their email. | Must | UC1 | 1 | Ordering |
| F2 | The Customer browses the restaurants with cuisine, district and open/closed status. | Must | UC2 | 1 | Catalog |
| F3 | The Customer filters restaurants by cuisine, district, or both. | Must | UC3 | 1 | Catalog |
| F4 | The Customer views the menu of a restaurant. | Must | UC4 | 1 | Catalog |
| F5 | The Customer manages a cart: adds items, changes quantities, removes items. | Must | UC5 | 1 | Ordering (asks Catalog) |
| F6 | The Customer places an order with cash payment and receives a receipt. | Must | UC6 | 1 | Ordering (asks Catalog) |
| F7 | The Customer lists their orders. Optional in Iteration 1; replaced by F16 in Iteration 2. | Could | UC7, UC13 | 1 | Ordering |
| F8 | The restaurant owner logs in with restaurant id and PIN, adds a menu item (name, category, price), changes a price, and marks an item available or unavailable. | Must | UC8 | 2 | Catalog |
| F9 | Restaurant listings show open/closed at the current time. A closed restaurant cannot be ordered from. | Must | UC2, UC5, UC6 | 2 | Catalog |
| F10 | An order is placed only if the subtotal reaches the restaurant's minimum basket. | Must | UC6 | 2 | Ordering |
| F11 | The owner lists new orders, accepts one with a preparation time or rejects it with a reason, and marks an accepted order READY. The Customer may cancel a PLACED order. | Must | UC9, UC10 | 2 | Ordering |
| F12 | A courier logs in with courier id and PIN and goes online or offline. | Must | UC11 | 2 | Delivery |
| F13 | An accepted order is assigned to the nearest free online courier, or waits until one is free. | Must | UC9 (also UC11, UC12 when a courier becomes free) | 2 | Delivery (asked by Ordering) |
| F14 | The assigned courier picks up a READY order and later delivers it. | Must | UC12 | 2 | Delivery (asks Ordering) |
| F15 | The delivery fee depends on the distance between the restaurant's district and the customer's district. | Must | UC6 | 2 | Ordering |
| F16 | Customers list their orders with status and courier. Owners list their open orders. Couriers see their current job. | Should | UC13, UC14, UC15 | 2 | Ordering; current job: Delivery |
| F17 | Customers, carts, orders, menu changes and couriers survive a restart of their service. | Must | All use cases | 2 | Each service, own data |
| F18 | Every system operation and every refusal is written to the log file of the service that handled it. | Should | All use cases | 2 | Each service, own log |

Notes:
- F13 and F15 are steps the system performs inside UC9 and UC6. They are not use cases of their own.
- F17 and F18 apply to every use case, so they are traced to "All use cases".

## 2. Business rules

BR-1 … BR-9 come from Iteration 1 (their wording here follows how `use-cases.md` applies them). BR-10 … BR-18 are new in Iteration 2. BR-12 replaces the delivery fee of BR-5 with a distance-based fee.

| ID | Rule | Feature(s) | Use case(s) | Owner service |
|---|---|---|---|---|
| BR-1 | Prices must be positive. A cart line quantity must be between 1 and 20. | F5, F6, F8 | UC5, UC6, UC8 | Catalog (price), Ordering (quantity) |
| BR-2 | A cart may contain items from only one restaurant. | F5 | UC5 | Ordering |
| BR-3 | Adding an item that is already in the cart increases its quantity; it does not create a second line. | F5 | UC5 | Ordering |
| BR-4 | An order needs a non-empty cart and a delivery address. | F6 | UC6 | Ordering |
| BR-5 | Order total = subtotal + delivery fee. Amounts are shown with two decimals and "TL". (The delivery fee itself is computed by BR-12.) | F5, F6 | UC5, UC6 | Ordering |
| BR-6 | Every order gets a unique, increasing order number and starts with the status PLACED. | F6 | UC6 | Ordering |
| BR-7 | A placed order keeps the prices of the time it was placed. The cart is emptied after a successful order. | F6, F8 | UC6, UC8 | Ordering |
| BR-8 | A customer's email must contain "@" and must be unique. | F1 | UC1 | Ordering |
| BR-9 | Invalid input never terminates the application; the system shows a clear message and lets the user try again. | All | All use cases | Console client and all services |
| BR-10 | A restaurant accepts carts and orders only while open for the current day. A day missing in `openingHours` means closed all day. An interval whose end is earlier than its start (11:00-02:00) runs past midnight into the next day. | F9 | UC2, UC5, UC6 | Catalog |
| BR-11 | An order can be placed only if its subtotal is at least the restaurant's minimum basket. | F10 | UC6 | Ordering |
| BR-12 | Delivery fee = 15.00 TL + 7.00 TL per started kilometre between the restaurant's district and the delivery district. Inside one district the distance is `sameDistrictKm`. The fee is fixed when the order is placed. | F15 | UC6 | Ordering |
| BR-13 | The owner may accept a PLACED order with a preparation time of 5–90 minutes, or reject it with a reason. The customer may cancel an order only while it is PLACED. | F11 | UC9, UC10 | Ordering |
| BR-14 | Order status changes only along PLACED → ACCEPTED → READY → PICKED_UP → DELIVERED. PLACED → REJECTED and PLACED → CANCELLED are the only other transitions. REJECTED, CANCELLED and DELIVERED are final. | F11, F14 | UC9, UC10, UC12 | Ordering |
| BR-15 | An ACCEPTED order is assigned to the nearest online courier without a job (from the courier's current district to the restaurant's district). Ties go to the lowest courier id. If no courier is free, the order waits; waiting orders are assigned in the order they were accepted, as soon as a courier becomes free (goes online or delivers). After a delivery, the courier's current district is the delivery district. | F13 | UC9, UC11, UC12 | Delivery |
| BR-16 | A courier has at most one active job. Only the assigned courier can pick up and deliver an order. Pick-up requires READY. A courier with a job cannot go offline. | F12, F14 | UC11, UC12 | Delivery |
| BR-17 | Menu changes affect only carts and future orders. An unavailable item cannot be added to a cart. If an item in a cart becomes unavailable, placing the order is refused until it is removed. A placed order keeps its prices (BR-7). | F8 | UC5, UC6, UC8 | Catalog (live menu), Ordering (cart and order) |
| BR-18 | Customers, orders (with status, fee and courier), menus and couriers (online state, district, job) are persisted and restored by the service that owns them when it starts. Missing state means "nothing yet". Damaged state is reported and that service does not start with partial data. | F17 | All use cases | Each service, own data |

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | Added the owner service of every feature and rule. | A rule lives in exactly one service. |
| 3 | F17, F18 and BR-18 are now per service. The cart is saved with its customer. | Each service stores and logs its own work; a service keeps no session in memory. |
