
# Glossary


| Term | Definition | Notes / rules (BR-x) | Aliases |
|---|---|---|---|
| Cart | A temporary place where a customer keeps selected menu items and their quantities before ordering. Items in the cart must belong to the same restaurant. | BR-2, BR-3, BR-7 | basket |
| Cart item | A menu item added to a customer's cart, along with how many of that item they want to order. | BR-2, BR-3 | |
| Courier | The person who collects a prepared order from a restaurant and brings it to the customer's delivery address. | BR-15, BR-16; owned by Delivery | delivery person |
| Cuisine | The main style of food offered by a restaurant. Customers can use it to find restaurants serving the kind of food they prefer. | F3 — Restaurant filtering | food type |
| Customer | A person who uses FoodFlow to choose meals and place orders. Their email address is used to identify their account. | BR-4, BR-8 | user |
| Delivery fee | An additional amount charged for bringing an order to the customer. It depends on the distance between the restaurant's district and the delivery district, and it is included in the final total. | BR-5, BR-12 | |
| District | A part of the city. Restaurants, delivery addresses and couriers are each in one district; the distances between districts are fixed data. | F3, BR-12, BR-15 | area |
| Menu item | A food or drink option available on a restaurant's menu. Each item has its own name and price. | BR-1 | dish |
| Order | A record of the food items, quantities and delivery details confirmed by a customer. It keeps the prices from the time the order was placed. | BR-4, BR-5, BR-6, BR-7 | |
| Order line | An individual entry in an order that stores a menu item's quantity and price when the order is placed. | BR-5, BR-7 | |
| Order status | A value showing the current stage of an order: PLACED, ACCEPTED, READY, PICKED_UP, DELIVERED, REJECTED or CANCELLED. | BR-6, BR-14 | |
| Payment | The way a customer pays for an order. FoodFlow accepts only cash when the order is delivered. | Cash on delivery | |
| Restaurant | A food business available on FoodFlow with its own menu, cuisine type, district, opening hours and minimum basket. | BR-2, BR-10, BR-11 | |
| Restaurant filter | A condition used to narrow the restaurant list by cuisine, district, or both. If nothing matches, FoodFlow informs the customer. | F3 — Restaurant filtering | |
| Opening hours | The daily time intervals during which a restaurant accepts items being added to carts and new orders. | F9, BR-10 | Business hours |
| Open restaurant | A restaurant that is currently within its opening hours. | F9, BR-10 | OPEN |
| Closed restaurant | A restaurant that is currently outside its opening hours. Customers cannot add its items to their carts or place orders from it. | F9, BR-10 | CLOSED |
| Overnight opening hours | An opening interval that starts on one day and ends after midnight on the following day. | F9, BR-10 | |
| Minimum basket | The smallest subtotal a restaurant accepts for an order. | BR-11 | |
| Preparation time | The number of minutes the owner gives when accepting an order. | BR-13 | |
| Waiting order | An accepted order that has no courier yet, because no online courier was free. | BR-15 | |
| Service | A program that runs on its own, owns its data and offers its operations over HTTP. FoodFlow has three. | BR-18 | microservice |
| Catalog | The service that owns restaurants, menus, opening hours and owner PINs. | BR-10, BR-17 | |
| Ordering | The service that owns customers, carts and orders. | BR-1 … BR-8, BR-11 … BR-14 | |
| Delivery | The service that owns couriers and the queue of waiting orders. | BR-15, BR-16 | |
| Console client | The program the actors use. It has no rules and no data; it calls the services. | BR-9 | CLI |
| Delivery job | What Delivery knows about an order: its number, the restaurant and the delivery address. It is either the active job of a courier or waiting in the queue. | BR-15, BR-16 | job |
| Service client | The class through which one service calls another. The domain owns its interface, so it can be replaced by a fake in tests. | | gateway |
| Starting data | The JSON files delivered with a service. They never change. | BR-18 | seed data |
| State | What a service has saved in its own `data/state/` folder. | BR-18 | |

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | Added the services, the console client, delivery job, waiting order, state and related terms. | New words of the service architecture. |
| 3 | Corrected delivery fee, district, restaurant and order status; removed promotion. | They still described Iteration 1; promotions are out of scope. |
