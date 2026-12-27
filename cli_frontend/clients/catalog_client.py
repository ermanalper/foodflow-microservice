from typing import Any
from urllib.parse import quote

from clients.service_client import ServiceClient


class CatalogClient(ServiceClient):
    def __init__(self, base_url: str, timeout: float) -> None:
        super().__init__("catalog", base_url, timeout)

    # httpx sends None as an empty value, and the catalog reads that as "no filter"
    def list_restaurants(self, cuisine: str | None, district: str | None) -> list[dict[str, Any]]:
        return self._request("GET", "/restaurants", query={"cuisine": cuisine, "district": district})

    def get_menu(self, restaurant_id: str) -> list[dict[str, Any]]:
        return self._request("GET", f"/restaurants/{quote(restaurant_id, safe='')}/menu")
