# API of the services

All bodies are JSON with `snake_case` names. The fields of every request and response model are in the class diagrams (`../diagrams/dcd-*-tiers.puml`). When the services are implemented, FastAPI writes the exact schema to `/openapi.json`; it must match this document.

## Errors

A refusal has the body `{"detail": "<message for the user>"}`.

| Code | Meaning | Errors |
|---|---|---|
| 400 | The input is wrong | `InvalidEmailError`, `UnknownDistrictError`, `MissingAddressError`, `InvalidQuantityError`, `InvalidPrepTimeError`, `MissingRejectionReasonError`, `InvalidPriceError`, `InvalidCredentialsError`, and a body that does not match the model |
| 404 | The thing in the request does not exist, or does not belong to this user | `RestaurantNotFoundError`, `MenuItemNotFoundError`, `CustomerNotFoundError`, `ItemNotInCartError`, `OrderNotFoundError`, `CourierNotFoundError` |
| 409 | The input is fine, but a business rule refuses it now | `CustomerExistsError`, `EmptyCartError`, `RestaurantClosedError`, `ItemUnavailableError`, `MultipleRestaurantsError`, `BelowMinimumBasketError`, `InvalidStatusTransitionError`, `CourierHasActiveJobError`, `NotAssignedCourierError`, `OrderStatusError` |
| 503 | Another service that is needed did not answer; nothing was changed | `ServiceUnavailableError` |
| 500 | The service could not save its data; nothing was changed | `PersistenceError` |

FastAPI answers 422 to an invalid body by default. Each `main.py` changes this to 400.

## Catalog (8001)

| Method and path | Request | Response | Errors |
|---|---|---|---|
| `GET /restaurants?cuisine=&district=` | – | 200 `list[RestaurantResponse]` | – |
| `GET /restaurants/{restaurant_id}` | – | 200 `RestaurantResponse` | 404 |
| `GET /restaurants/{restaurant_id}/menu` | – | 200 `list[MenuItemResponse]` | 404 |
| `GET /restaurants/{restaurant_id}/open?at=` | `at`: date and time, default now | 200 `OpenResponse` | 400, 404 |
| `POST /owners/login` | `OwnerLoginRequest` | 200 `OwnerLoginResponse` | 400 |
| `POST /restaurants/{restaurant_id}/menu` | `AddMenuItemRequest` | 201 `MenuItemResponse` | 400, 404 |
| `PATCH /restaurants/{restaurant_id}/menu/{item_id}` | `UpdateMenuItemRequest` | 200 `MenuItemResponse` | 400, 404 |

## Ordering (8002)

A customer is identified by email, so continuing as an existing customer is `GET /customers/{email}`.

| Method and path | Request | Response | Errors |
|---|---|---|---|
| `POST /customers` | `RegisterCustomerRequest` | 201 `CustomerResponse` | 400, 409 |
| `GET /customers/{email}` | – | 200 `CustomerResponse` | 404 |
| `GET /customers/{email}/cart` | – | 200 `CartResponse` | 404, 503 |
| `POST /customers/{email}/cart/items` | `AddCartItemRequest` | 200 `CartResponse` | 400, 404, 409, 503 |
| `PATCH /customers/{email}/cart/items/{item_id}` | `ChangeQuantityRequest` | 200 `CartResponse` | 400, 404, 503 |
| `DELETE /customers/{email}/cart/items/{item_id}` | – | 200 `CartResponse` | 404, 503 |
| `DELETE /customers/{email}/cart` | – | 200 `CartResponse` | 404 |
| `POST /customers/{email}/orders` | – | 201 `OrderResponse` | 400, 404, 409, 503 |
| `GET /customers/{email}/orders` | – | 200 `list[OrderResponse]` | 404 |
| `GET /restaurants/{restaurant_id}/orders?status=` | `status`: default all open orders | 200 `list[OrderResponse]` | 400 |
| `GET /orders/{order_number}` | – | 200 `OrderResponse` | 404 |
| `POST /orders/{order_number}/cancel` | `CancelOrderRequest` | 200 `OrderResponse` | 404, 409 |
| `POST /orders/{order_number}/accept` | `AcceptOrderRequest` | 200 `OrderResponse` | 400, 404, 409, 503 |
| `POST /orders/{order_number}/reject` | `RejectOrderRequest` | 200 `OrderResponse` | 400, 404, 409 |
| `POST /orders/{order_number}/ready` | `MarkReadyRequest` | 200 `OrderResponse` | 404, 409 |
| `POST /orders/{order_number}/courier` | `AssignCourierRequest` | 200 `OrderResponse` | 404, 409 |
| `POST /orders/{order_number}/picked-up` | – | 200 `OrderResponse` | 404, 409 |
| `POST /orders/{order_number}/delivered` | – | 200 `OrderResponse` | 404, 409 |

The last three are called only by Delivery. The owner and customer requests carry `restaurant_id` or `email`, so Ordering can refuse an order that belongs to someone else (404).

## Delivery (8003)

| Method and path | Request | Response | Errors |
|---|---|---|---|
| `POST /couriers/login` | `CourierLoginRequest` | 200 `CourierResponse` | 400 |
| `POST /couriers/{courier_id}/online` | – | 200 `CourierResponse` | 404 |
| `POST /couriers/{courier_id}/offline` | – | 200 `CourierResponse` | 404, 409 |
| `POST /assignments` | `AssignmentRequest` | 200 `AssignmentResponse`; both fields are `null` if the order waits | 400 |
| `POST /couriers/{courier_id}/pickup/{order_number}` | – | 200 `CourierResponse` | 404, 409, 503 |
| `POST /couriers/{courier_id}/deliver/{order_number}` | – | 200 `CourierResponse` | 404, 409, 503 |
| `GET /couriers/{courier_id}/job` | – | 200 `JobResponse` or `null` | 404, 503 |

`POST /assignments` is called only by Ordering. Repeating it for the same order returns the same answer.

## Calls between services

| Caller | Request | Used by |
|---|---|---|
| Ordering → Catalog | `GET /restaurants/{restaurant_id}`, `GET /restaurants/{restaurant_id}/open?at=`, `GET /restaurants/{restaurant_id}/menu` | Cart and place order |
| Ordering → Delivery | `POST /assignments` | Accept order |
| Delivery → Ordering | `POST /orders/{order_number}/picked-up`, `POST /orders/{order_number}/delivered` | Pick up, deliver |
| Delivery → Ordering | `POST /orders/{order_number}/courier` | A waiting order gets a courier |
| Delivery → Ordering | `GET /orders/{order_number}` | View current job |

## Additions to the API in the brief

| Addition | Why |
|---|---|
| Change, remove and clear in the cart | F5 |
| `GET /customers/{email}` | An existing customer continues with their email (F1) |
| `GET /restaurants/{restaurant_id}` | Ordering needs the minimum basket and the district (BR-11, BR-12) |
| `POST /orders/{order_number}/courier` | A courier can be assigned after the order was accepted (BR-15, F16) |
| `GET /orders/{order_number}` | The current job shows the order status (F16) |
| Delivery address and restaurant name in `POST /assignments` | The courier sees them, and moves to the delivery district (BR-15, F16) |

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | New document. | The services talk to each other and to the client over HTTP. |
