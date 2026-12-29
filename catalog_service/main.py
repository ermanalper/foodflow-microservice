from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

import dependencies
from api import restaurant_router
from api.error_handlers import add_error_handlers
from api.request_logging import add_request_logging
from domain.errors import PersistenceError
from infrastructure.logging_config import close_file_handlers, configure_logging


# Created before the first request, so damaged data stops the service at start (BR-18)
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger = configure_logging(dependencies.DATA_DIR / "state" / "catalog.log")
    try:
        try:
            dependencies.get_restaurant_service()
        except PersistenceError as error:
            logger.error("Startup failed: %s", error.message)
            raise
        logger.info("Catalog service started.")
        yield
    finally:
        close_file_handlers(logger)


app = FastAPI(title="FoodFlow Catalog", lifespan=lifespan)
app.include_router(restaurant_router.router)
add_request_logging(app)
add_error_handlers(app)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)
