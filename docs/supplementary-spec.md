
# Supplementary specification (FURPS+)

Write requirements that can be checked. "Fast" is not checkable; "the restaurant list appears within 1 second for 100 restaurants" is.

| Category | Requirement | How we check it |
|---|---|---|
| Functionality (cross-cutting) | All monetary amounts are displayed with 2 decimal places and "TL". | Run the application and verify the displayed menu prices, cart totals, delivery fees, and order receipt. |
| Functionality (logging, F18) | Each service writes every request and every refusal to its own log file, with a timestamp. | Run the demo script, open the three log files, and find the lines of one accepted order in Ordering and Delivery. |
| Functionality (time, `FOODFLOW_TIME`) | Each service reads its start time from the environment variable `FOODFLOW_TIME=YYYY-MM-DDTHH:MM`, otherwise it uses the system clock. The domain never reads the real clock; a clock object is passed in. | Start with `FOODFLOW_TIME=2026-11-20T21:30` and check open/closed in the restaurant list; repeat with a time outside the opening hours. Tests use a fixed clock. |
| Usability | Invalid input and refused operations display a short, clear message that says why, and allow the user to try again. No stack trace is shown. | Enter invalid options and refused operations (closed restaurant, below minimum basket, wrong courier) in the console client. |
| Reliability (input) | Invalid user input must not stop the console client or a service. | Test empty, incorrect and out-of-range inputs and verify that the client and the services continue running. |
| Reliability (persistence, F17) | After a restart, each service restores its own data: Catalog the menu changes; Ordering the customers, carts and orders (with status, fee and courier); Delivery the couriers (online state, district, job) and the waiting queue. | A DAL round-trip test (save, load into a fresh repository, compare). Manual check: restart all services and compare. |
| Reliability (damaged data, BR-18) | A damaged state file is reported and that service does not start with partial data. Missing state means "nothing yet". | Test with a corrupted and with a missing state file in a temporary folder. |
| Reliability (a service is down) | If a called service does not answer within the timeout, the caller refuses the operation with a clear message (503) and leaves its own data unchanged. It never crashes and never half-saves. Operations that do not need the stopped service still work. | Stop Delivery and accept an order: the refusal is shown and the order is still `PLACED`. Start Delivery again and accept the same order. |
| Performance | The restaurant list appears within 1 second for 100 restaurants. Every console command responds within 1 second with the Iteration 2 data while all services run. | Measure the restaurant list with 100 restaurants and each command of the demo script. |
| Supportability (tests) | At least 10 meaningful pytest tests that check rules: domain rules, at least two API tests with `TestClient`, one DAL round trip, and one domain test with a fake of another service. Tests use no real clock, no real state files and no running service. | Run `pytest` in each service. |
| Supportability (type hints) | All functions have type hints and Pyright reports no errors. | Run `pyright` in each project. |
| Supportability (independence) | Each service starts, runs its tests and stores its data without the code or files of another service. | Check that no service imports another one; run the tests of one service alone. |
| Supportability (start-up) | One command starts the three services, following only the README. | Follow the README on a second computer. |
| + Implementation / constraints | Python 3.12+, FastAPI, Pydantic only for requests and responses, `httpx` between services. Each service has three tiers (API, domain, infrastructure). State is stored in JSON files with hand-written mapping. No ORM, no pickle, no dumping of objects with `__dict__`. | Check `requirements.txt` and the imports of each tier, and read the repositories for forbidden tools. |
| + Interfaces | The services talk only through REST on ports 8001 (Catalog), 8002 (Ordering) and 8003 (Delivery), described in `design/api.md`. Starting data: `catalog_service/data/restaurants.json`, `ordering_service/data/districts.json`, `delivery_service/data/districts.json` and `delivery_service/data/couriers.json`. These files never change at run time; each service writes only to its own `data/state/` folder. | Compare `/openapi.json` of each service with `design/api.md`; verify that the starting data is unchanged after a run and that a menu change survives a restart. |
| + Legal / business rules | The application must follow business rules BR-1 through BR-18 (see `functional-requirements.md`). | Verify each business rule using tests and console scenarios. |

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | Added: behaviour when a service is down, independence of the services, start-up with one command, type hints. | New quality requirements of the service architecture. |
| 3 | Logging, persistence and time are now per service; `--time` became `FOODFLOW_TIME`. | There are three processes instead of one. |
| 3 | Java, Maven, JUnit and Javadoc were replaced by Python, pytest and Pyright. | The system was rewritten in Python. |
| 3 | Menu changes are no longer written into `restaurants.json`. | The starting data stays unchanged; Catalog saves to its own state. |
