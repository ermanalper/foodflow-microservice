from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

import dependencies
from api import customer_router, order_router
from api.error_handlers import add_error_handlers
from api.request_logging import add_request_logging
from domain.errors import PersistenceError
from infrastructure.logging_config import close_file_handlers, configure_logging


# Created before the first request, so damaged data stops the service at start (BR-18)
def _init_services() -> None:
    dependencies.get_customer_service()
    dependencies.get_order_service()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger = configure_logging(dependencies.DATA_DIR / "state" / "ordering.log")
    try:
        try:
            _init_services()
        except PersistenceError as error:
            logger.error("Startup failed: %s", error.message)
            raise
        logger.info("Ordering service started.")
        yield
    finally:
        close_file_handlers(logger)


app = FastAPI(title="FoodFlow Ordering", lifespan=lifespan)
app.include_router(customer_router.router)
app.include_router(order_router.router)
add_request_logging(app)
add_error_handlers(app)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8002)
