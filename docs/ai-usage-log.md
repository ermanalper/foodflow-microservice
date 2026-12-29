# AI usage log

Record every use of an AI assistant (ChatGPT, Claude, Copilot, …) for this iteration.
Undisclosed use is treated as an academic-integrity violation (see the syllabus).

## Iteration 3

| Date | Member | Tool | What we asked / used it for | What we accepted, changed or rejected — and why |
|---|---|---|---|---|
| 2026-12-26 | Erman Alper | Claude | Asked for help adapting Iteration 2 UML diagrams into Python microservice DCDs, DSDs, and `api.md`. | Reviewed service boundaries and Python type hints; kept cross-service calls synchronous and committed the design before code. |
| 2026-12-27 | Erman Alper | Gemini | Asked how to structure the shared `Dockerfile` and `compose.yaml` for the three FastAPI services. | Accepted the shared `Dockerfile` and `data/state/` volume mounts so state and logs persist across restarts. |
| 2026-12-27 | Erman Alper | Claude | Asked for idiomatic Python patterns (`@dataclass`, `Decimal`, `Protocol`) while implementing Catalog browsing and Cart (F2–F5). | Adapted the suggested repository and router structure; kept domain models independent of FastAPI/Pydantic and verified with `pytest`. |
| 2026-12-27 | Abdullah Talip Altun | ChatGPT | Asked how to implement atomic JSON file writes and `Decimal` serialization in `JsonOrderRepository` (F6). | Accepted temporary-file atomic writes with a lock; rejected ORM and Pydantic storage suggestions per project rules. |
| 2026-12-28 | Fahrettin Enes Şahin | Gemini | Asked for help with FastAPI schemas and CLI commands for owner login and menu management (F8). | Adapted the schemas and endpoints to match `api.md` and verified price and availability updates with unit and router tests. |
| 2026-12-28 | Deniz Uzuner | ChatGPT | Asked for help with `HttpDeliveryClient` timeouts, 503 error handling, and order management endpoints (F11). | Adapted the timeout handling and ensured remote delivery calls run before saving so failed calls do not leave half-saved orders. |
| 2026-12-29 | Abdullah Talip Altun | Claude | Asked to fix a Python 3.12 annotation-order error in `test_order_service.py` and check courier assignment edge cases (F12, F13). | Reordered the test fake to keep type annotations intact and verified nearest-courier and waiting-queue rules (BR-15) with `pytest`. |
| 2026-12-29 | Cem Demir | Claude | Asked how to add F18 per-service file logging and central FastAPI error handling without coupling domain classes to I/O or logging PINs. | Rejected logging inside domain services; used separate logging and middleware modules, then fixed `DATA_DIR` lookup and handler cleanup after running `pytest`. |
| 2026-12-29 | Deniz Uzuner | ChatGPT | Asked for help integrating the courier current-job view (F16) across Delivery, Ordering, and `cli_frontend`. | Adjusted the response mapping to expose only needed fields and verified with automated tests. |
| 2026-12-29 | Cem Demir | Gemini | Asked for help resolving `pyright` type errors, fixed test timestamps, and BR-5 CLI currency formatting (`TRY` vs `TL`). | Changed the HTTP client `query` parameter to `Mapping`, fixed remaining `datetime.now()` calls, and formatted CLI amounts as `TL` while keeping domain `TRY`. |
| 2026-12-29 | Batuhan Barutçu | ChatGPT | Asked for a checklist to verify end-to-end demo flows, stopped-service 503 handling, and restart persistence (BR-18). | Adapted the checklist to the brief's demo steps and used it for manual verification and report checks. |
| 2026-12-29 | Cem Demir | Claude | Asked to cross-check PlantUML DCDs, OpenAPI exports, and deliverable PDFs against the repository. | Synced the tier and CLI DCDs with final code, fixed PDF rendering issues, and verified paths and test counts (`552`) against the repo. |
