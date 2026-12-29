# Iteration plan — Iteration 3

**Goal:** the FoodFlow system of Iteration 2, rewritten in Python as three services (Catalog, Ordering, Delivery) and a console client.

**Deadline:** Tuesday 29 December 2026, 19:00, tag `iteration-3` on `main`.

## Steps

| Step | Result | Owner |
|---|---|---|
| 1. Design | `docs/` updated and committed **before** the service code | Erman Alper |
| 2. Port | Domain classes and rules in Python with pytest tests, JSON repositories | Erman Alper, Abdullah Talip Altun, Deniz Uzuner, Fahrettin Enes Şahin, Cem Demir, Batuhan Barutçu |
| 3. Split | FastAPI routers, calls between services, console client, a stopped service handled | Erman Alper, Abdullah Talip Altun, Deniz Uzuner, Fahrettin Enes Şahin, Cem Demir, Batuhan Barutçu |
| 4. Finish | Demo script runs, README and run script, `openapi.json` of each service, report | Cem Demir, Batuhan Barutçu, Fahrettin Enes Şahin |

## Responsibilities

| Part | Owner | Reviewer |
|---|---|---|
| Catalog service | Erman Alper, Fahrettin Enes Şahin, Cem Demir, Batuhan Barutçu | Abdullah Talip Altun, Deniz Uzuner |
| Ordering service | Erman Alper, Abdullah Talip Altun, Deniz Uzuner, Cem Demir | Fahrettin Enes Şahin, Batuhan Barutçu |
| Delivery service | Abdullah Talip Altun, Deniz Uzuner, Cem Demir, Batuhan Barutçu | Erman Alper, Fahrettin Enes Şahin |
| Console client and run script | Erman Alper, Abdullah Talip Altun, Deniz Uzuner, Fahrettin Enes Şahin | Cem Demir, Batuhan Barutçu |
| Analysis and design documents | Erman Alper | Abdullah Talip Altun, Cem Demir |
| Report | Cem Demir, Batuhan Barutçu, Fahrettin Enes Şahin | Erman Alper, Deniz Uzuner |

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
