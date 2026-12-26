# Iteration plan — Iteration 3

**Goal:** the FoodFlow system of Iteration 2, rewritten in Python as three services (Catalog, Ordering, Delivery) and a console client.

**Deadline:** Tuesday 29 December 2026, 19:00, tag `iteration-3` on `main`.

## Steps

| Step | Result | Owner |
|---|---|---|
| 1. Design | `docs/` updated and committed **before** the service code | TODO |
| 2. Port | Domain classes and rules in Python with pytest tests, JSON repositories | TODO |
| 3. Split | FastAPI routers, calls between services, console client, a stopped service handled | TODO |
| 4. Finish | Demo script runs, README and run script, `openapi.json` of each service, report | TODO |

## Responsibilities

| Part | Owner | Reviewer |
|---|---|---|
| Catalog service | TODO | TODO |
| Ordering service | TODO | TODO |
| Delivery service | TODO | TODO |
| Console client and run script | TODO | TODO |
| Analysis and design documents | TODO | TODO |
| Report | TODO | TODO |

## Risks

| Risk | What we do |
|---|---|
| The API changes while two services are written at the same time | `design/api.md` is agreed first; a change needs a review from the other service's owner |
| Services work alone but not together | Run the demo script end to end as soon as step 3 starts |
| An operation is half saved when a service stops | Call the other service first, save afterwards; test with a fake that does not answer |

## Change log

| Iteration | Change | Why |
|---|---|---|
| 3 | New plan for Iteration 3. | The work is split by service. |
