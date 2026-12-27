# Vision and scope (≤ 1 page)

## Problem statement
FoodFlow solves a real life problem by connecting the restaurants, couriers and customers. FoodFlow allows
customers to order food from any restaurant easily, and assigns the deliveries to couriers. It helps
the couriers to have packages to deliver, customers to eat and the restaurants to sell food.

## Stakeholders and actors
| Stakeholder / actor | Interest or goal | Identified by |
|---|---|---|
| Customer | Order food | email |
| Restaurant owner | Manage their restaurants | restaurant id + PIN |
| Courier | Deliver the food | courier id + PIN |


## Key features (whole product)
1. Search / filter restaurants
2. Manage order cart
3. Place an order with cash on delivery
4. Have the restaurant owners manage their menus (add items, change prices, mark items unavailable)
5. Have the restaurant owners manage orders: accept, reject, mark as READY etc.
6. Assign deliveries to couriers
7. Customer sees the order status and courier
8. Data survives restart


## Goals
1. A customer can order only from a restaurant that is open and can follow the order until it is delivered.
2. A restaurant owner keeps the menu correct and decides which orders the restaurant will prepare.
3. Every accepted order reaches a courier without manual assignment, and the nearest free courier is preferred.
4. The delivery fee is fair: it depends on the distance between the restaurant and the customer.
5. Nothing is lost when a service restarts, and every operation can be traced in the logs of the services.
6. If one service is stopped, the others keep their data correct and the user sees a clear message.

## Scope of Iteration 3
All features F1–F18 and business rules BR-1…BR-18 of Iteration 2 still hold, with the same data files. BR-18
now means: each service persists and restores its own data.

The Java program is rewritten in Python as three services (Catalog, Ordering, Delivery) and a console client. There is nothing new for the customer.

Out of scope: online payment, promotions, notifications, ratings, authentication beyond the PINs, a graphical interface, an API gateway.



## Assumptions and constraints
1. Everything the users change (customers, orders, menu changes, couriers) is kept: each service saves its own data and nothing is lost when it restarts.
2. The application is a text-based console program; no graphical interface is needed.
3. One console client serves all three actors; to switch the user, log out and log in again. The client needs the three services to be running.
4. The demo can start the services at a chosen date and time (`FOODFLOW_TIME`), so opening hours can be shown at any moment.
5. Districts and the distances between them are fixed data supplied with the services.

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | Scope, goals and assumptions now describe three services and a console client. | The system was split into services. |
| 3 | Promotions, discounts and ratings were removed from the product description. | They are out of scope in the final iteration. |
