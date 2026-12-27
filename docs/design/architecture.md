# Architecture

FoodFlow is three FastAPI services and a console client. Each service runs as its own process and owns its data. A service never reads the data of another service; it asks that service over HTTP.

Diagrams: `../diagrams/component-diagram.puml` (services and calls), `../diagrams/package-diagram.puml` (tiers), `../diagrams/dcd-*.puml` (classes), `../diagrams/dsd-*.puml` (sequences). All endpoints are in `api.md`, all console commands in `cli.md`.

## Services

| Service (port) | Owns: data | Owns: rules | Calls |
|---|---|---|---|
| Catalog (8001), `catalog_service` | Restaurants, menus, opening hours, owner PINs | Menu management (F8), open or closed (BR-10), live prices and availability (BR-1, BR-17) | None |
| Ordering (8002), `ordering_service` | Customers, carts, orders, its own copy of the districts | Cart, customer and order rules (BR-1 … BR-8), minimum basket (BR-11), delivery fee (BR-12), order status (BR-13, BR-14), price snapshot (BR-7, BR-17) | Catalog, Delivery |
| Delivery (8003), `delivery_service` | Couriers, waiting queue, its own copy of the districts | Courier assignment (BR-15), one job per courier (BR-16) | Ordering |
| Console client, `cli_frontend` | Nothing, only the current session (role and id) | None | All three |

BR-9 (friendly errors) applies to the client and all services. BR-18 (persistence) applies to each service for its own data.

## Why the boundaries are here

- **High cohesion:** the data and the rules that use it are in the same service. The cart and the order are both in Ordering because placing an order turns one into the other.
- **Low coupling:** Catalog calls no one. The other services know only its API, not how it stores menus.
- **District data is copied, not shared:** Ordering needs it for the fee and Delivery needs it for the nearest courier. It is small reference data that does not change at run time, so a separate service would only add calls.

## Tiers inside a service

| Tier | Package | Responsibility | Must not |
|---|---|---|---|
| API | `api` | FastAPI routers and Pydantic request/response models. Calls one domain service method and maps the result or refusal to an HTTP response (400, 404, 409, 503). | Contain business rules. |
| Domain | `domain` | Entities and rules, the service interfaces and implementations (`services`), and the interfaces for storage (`repositories`) and for other services (`clients`). | Import FastAPI or httpx; read files or the real clock. |
| Infrastructure | `infrastructure` | `dal`: repositories with hand-written mapping, no ORM. `clients`: httpx calls to other services, each with a timeout. | Contain business rules. |

The dependencies go one way: `api → domain ← infrastructure`.

The domain defines the repository and client interfaces, and `infrastructure` implements them (**Dependency Inversion Principle**). The domain can therefore be tested with fakes, without files or a running service.

The `dependencies.py` of each service is its **composition root**: for every repository, client, domain service and the clock it has one function, such as `get_customer_service() -> CustomerService`, which creates the implementation at the first call and then always returns the same object. A router asks for it with `Depends(get_customer_service)`, so its code names only the interface, and tests replace the function with a fake (`app.dependency_overrides`). `main.py` creates the FastAPI app and calls these functions at start, so damaged data stops the service. Routers do not catch errors: `api/error_handlers.py` turns every `DomainError` into a status code in one place. The clock starts from `FOODFLOW_TIME` if it is set, otherwise the system clock is used.

## Cross-service calls

| When | Call | Purpose |
|---|---|---|
| Item added to a cart, order placed | Ordering → Catalog | Open or closed, item exists, availability, price |
| Owner accepts an order | Ordering → Delivery | Assign the nearest free courier, or put the order in the queue |
| Courier picks up or delivers | Delivery → Ordering | Change the order status |
| A waiting order gets a courier | Delivery → Ordering | Tell Ordering which courier was assigned, so the customer can see it (F16) |

All calls are synchronous REST. **If the called service does not answer, the caller refuses the operation with a clear message (503) and leaves its own data unchanged.** To make this possible, the caller makes the remote call first and saves its own change only after a successful answer.

- The assignment request also carries the delivery address, because after a delivery the courier's district becomes the delivery district (BR-15).
- Assigning is safe to repeat: if Ordering asks twice for the same order, Delivery returns the same answer. So if Ordering fails to save an accepted order, the owner can accept it again.

## Data and logging

- Each service stores its data in JSON files, with hand-written mapping field by field, as in Iteration 2. We chose JSON over SQLite because the data is small and the Iteration 2 mapping can be ported.
- The files in `data/` are the starting data and are never changed. At run time a service writes only to its own `data/state/` folder.
- Missing state means "nothing yet". If a state file is damaged, the service reports it and does not start (BR-18).
- Each service writes its requests and refusals to its own log file (F18).

## Open points

- If Delivery assigns a courier but its answer is lost, the order stays `PLACED` while the courier has a job. Accepting again repairs this, but rejecting or cancelling the order would leave the courier with a job that cannot be finished.
- What happens if Ordering marks an order DELIVERED but Delivery then fails to save its courier.

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | One Java program became three Python services and a console client. The `ui` tier was replaced by the `api` tier and the client; `dal` moved under `infrastructure`, next to the new `clients`. | Required by the Iteration 3 brief. |
| 3 | `DependencyContainer` was replaced by a `dependencies.py` in each service. | Each service starts on its own; the routers get their services with `Depends()`. |
| 3 | Menu changes are no longer written back into `restaurants.json`. | Catalog reads the file at first start and then uses its own `data/state/` folder, so the reference file stays unchanged. |
| 3 | The Iteration 2 "Known deviations" section was removed. | It described Java classes that no longer exist. |
