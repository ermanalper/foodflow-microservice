from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from api import courier_router
from api.error_handlers import add_error_handlers
from dependencies import get_courier_service


# Created before the first request, so damaged data stops the service at start (BR-18)
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    get_courier_service()
    yield


app = FastAPI(title="FoodFlow Delivery", lifespan=lifespan)
app.include_router(courier_router.router)
add_error_handlers(app)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8003)
