from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from api import customer_router, order_router
from api.error_handlers import add_error_handlers
from dependencies import get_customer_service, get_order_service


# Created before the first request, so damaged data stops the service at start (BR-18)
def _init_services() -> None:
    get_customer_service()
    get_order_service()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    _init_services()
    yield


app = FastAPI(title="FoodFlow Ordering", lifespan=lifespan)
app.include_router(customer_router.router)
app.include_router(order_router.router)
add_error_handlers(app)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8002)
