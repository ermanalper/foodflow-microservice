from collections.abc import Mapping
from typing import Any

import httpx

from errors import ServiceError


# Turns a refusal, an unexpected answer or a stopped service into a ServiceError
class ServiceClient:
    def __init__(self, service_name: str, base_url: str, timeout: float) -> None:
        self._service_name = service_name
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None, query: Mapping[str, str | None] | None = None
    ) -> Any:
        try:
            response = self._http.request(method, path, json=body, params=query)
        except httpx.RequestError as error:
            raise ServiceError(
                f"The {self._service_name} service is not available now. Please try again later."
            ) from error
        try:
            answer = response.json()
            if response.is_success:
                return answer
            message = str(answer["detail"])
        except (ValueError, KeyError, TypeError) as error:  # not an answer of our API
            raise ServiceError(
                f"The {self._service_name} service gave an unexpected answer ({response.status_code})."
            ) from error
        raise ServiceError(message)
