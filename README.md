# FoodFlow — Microservices (Iteration 3)

FoodFlow is rewritten in Python as three independent FastAPI services and a console client. Each service owns its data and logs under its own `data/state/` directory and communicates with the others over synchronous HTTP (with timeouts).

## Requirements & Services

- **Python 3.12+** (the container image in `Dockerfile` uses `python:3.14-slim`)
- **Docker** (optional, recommended for one-command startup with `compose.yaml`)

| Component | Directory | Port | OpenAPI spec |
|---|---|---|---|
| Catalog service | `catalog_service/` | `8001` (`http://127.0.0.1:8001`) | `docs/design/openapi-catalog.json` |
| Ordering service | `ordering_service/` | `8002` (`http://127.0.0.1:8002`) | `docs/design/openapi-ordering.json` |
| Delivery service | `delivery_service/` | `8003` (`http://127.0.0.1:8003`) | `docs/design/openapi-delivery.json` |
| Console client | `cli_frontend/` | — (connects to `8001`, `8002`, `8003`) | — |

## Installation

Each package has its own `requirements.txt`. Create and activate a virtual environment, then install the dependencies you need.

If you run the three services with Docker Compose, you only need the console client dependencies locally:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r cli_frontend/requirements.txt
```

To run all services or all test suites locally, install each package's `requirements.txt`:

```bash
pip install -r catalog_service/requirements.txt
pip install -r ordering_service/requirements.txt
pip install -r delivery_service/requirements.txt
pip install -r cli_frontend/requirements.txt
```

## Running the System

### Option A: One-command startup with Docker Compose

From the repository root:

```bash
FOODFLOW_TIME=2026-11-20T21:30 docker compose up --build
```

`compose.yaml` mounts `./<service>/data/state:/app/data/state` for each service, so persisted state and `*.log` files survive container restarts and are visible on the host.

In a separate terminal, start the console client:

```bash
cd cli_frontend && python3 main.py
```

### Option B: Local startup (without Docker)

Start each package from its own directory in a separate terminal:

```bash
cd catalog_service && FOODFLOW_TIME=2026-11-20T21:30 python3 main.py
cd ordering_service && FOODFLOW_TIME=2026-11-20T21:30 python3 main.py
cd delivery_service && FOODFLOW_TIME=2026-11-20T21:30 python3 main.py
cd cli_frontend && python3 main.py
```

If `FOODFLOW_TIME` is omitted, each service uses the system clock.

## Demo Script (Iteration 3 Brief, Section 6)

Seed reference data used below (`catalog_service/data/restaurants.json`, `delivery_service/data/couriers.json`):
- Restaurant `R01` (**Kebapçı Mehmet**, Kadıköy, owner PIN `1111`, minimum basket `150.00`, Friday `10:00-23:00`):
  - `R01-01` Lahmacun (`140.00`)
  - `R01-04` Mercimek Çorbası (`90.00`)
  - `R01-05` Ayran (`40.00`)
- Courier `C01` (**Ahmet Şimşek**, Kadıköy, PIN `1111`)
- Courier `C06` (**Ayşe Çelik**, Maltepe, PIN `6666`)

### Step 3: Start at `2026-11-20T21:30`, update menu, bring couriers online

Start the services with `FOODFLOW_TIME=2026-11-20T21:30` and run the console client (`cd cli_frontend && python3 main.py`):

```text
owner-login R01 1111
change-price R01-01 160
set-availability R01-04 off
logout
courier-login C01 1111
online
logout
courier-login C06 6666
online
logout
```

### Step 4: Customer in Kadıköy fills cart, triggers refusals, places order

```text
register
# Enter interactively: Name, Surname, Email, District: Kadıköy, Street: Moda Cad. 10
add R01-04 1
# Refused: R01-04 is unavailable
add R01-05 1
order
# Refused: subtotal 40.00 is below minimum basket 150.00
add R01-01 1
cart
order
# Placed as order 1001; delivery fee is 29.00 (Kadıköy -> Kadıköy, 2.0 km)
logout
```

### Step 5: Accept, mark ready, pick up, deliver, and inspect logs

```text
owner-login R01 1111
list-orders --new
accept 1001 20
# Delivery assigns C01
ready 1001
logout
courier-login C06 6666
pick-up 1001
# Refused: order 1001 is assigned to C01
logout
courier-login C01 1111
job
pick-up 1001
deliver 1001
logout
```

Show the per-service log files in another terminal:

```bash
cat catalog_service/data/state/catalog.log
cat ordering_service/data/state/ordering.log
cat delivery_service/data/state/delivery.log
```

### Step 6: Stop Delivery, verify friendly refusal and no half-save

First, place a second order as the same customer:

```text
login
# Enter the email registered in Step 4
add R01-01 1
order
# Placed as order 1002
logout
```

Stop only the Delivery service:

```bash
docker compose stop delivery
```

Try accepting order `1002` as the owner:

```text
owner-login R01 1111
accept 1002 20
# Refused with a 503 message (Delivery unavailable)
list-orders --new
# Order 1002 is still PLACED (nothing half-saved)
```

Start Delivery again and accept the same order:

```bash
docker compose start delivery
```

```text
accept 1002 20
logout
```

### Step 7: Restart all services and verify persistence (BR-18)

```bash
docker compose down && FOODFLOW_TIME=2026-11-20T21:30 docker compose up
```

In `cli_frontend`:

```text
menu R01
# Shows R01-01 with updated price 160.00 and R01-04 UNAVAILABLE
login
list-orders
# Shows orders 1001 and 1002 with their statuses and courier
logout
courier-login C01 1111
job
logout
```

## Running Tests

Run `pytest` inside each package directory separately (552 tests total):

```bash
cd catalog_service && pytest     # 96 tests
cd ordering_service && pytest    # 251 tests
cd delivery_service && pytest    # 103 tests
cd cli_frontend && pytest        # 102 tests
```

## Further Documentation

- Architecture & service boundaries: `docs/design/architecture.md`
- HTTP API contract: `docs/design/api.md`
- CLI commands: `docs/design/cli.md`
- UML diagram sources: `docs/diagrams/`
