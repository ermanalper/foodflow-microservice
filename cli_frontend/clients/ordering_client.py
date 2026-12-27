from typing import Any
from urllib.parse import quote

import httpx

from errors import ServiceError


class OrderingClient:
    def __init__(self, base_url: str, timeout: float) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def register(self, customer: dict[str, str]) -> dict[str, Any]:
        return self._request("POST", "/customers", customer)

    def get_customer(self, email: str) -> dict[str, Any]:
        return self._request("GET", f"/customers/{quote(email, safe='')}")

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        try:
            response = self._http.request(method, path, json=body)
        except httpx.RequestError as error:
            raise ServiceError("The ordering service is not available now. Please try again later.") from error
        try:
            answer = response.json()
            if response.is_success:
                return answer
            message = str(answer["detail"])
        except (ValueError, KeyError, TypeError) as error:  # not an answer of our API
            raise ServiceError(f"The ordering service gave an unexpected answer ({response.status_code}).") from error
        raise ServiceError(message)
