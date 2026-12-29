import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

logger = logging.getLogger(__name__)


# Pure Fabrication (SRP): logs every HTTP request centrally so routers stay focused on endpoints.
def add_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_requests(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        target = f"{request.url.path}?{request.url.query}" if request.url.query else request.url.path
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("%s %s -> 500", request.method, target)
            raise
        logger.info("%s %s -> %d", request.method, target, response.status_code)
        return response
