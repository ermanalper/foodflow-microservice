from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from api import restaurant_router
from api.error_handlers import add_error_handlers
from dependencies import get_restaurant_service


# Created before the first request, so damaged data stops the service at start (BR-18)
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    get_restaurant_service()
    yield


app = FastAPI(title="FoodFlow Catalog", lifespan=lifespan)
app.include_router(restaurant_router.router)
add_error_handlers(app)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)
