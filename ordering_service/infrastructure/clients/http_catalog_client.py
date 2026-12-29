from datetime import datetime
from decimal import Decimal
from typing import Any
from urllib.parse import quote

import httpx

from domain.clients.catalog_client import CatalogClient
from domain.errors import RestaurantNotFoundError, ServiceUnavailableError
from domain.menu_item_info import MenuItemInfo
from domain.money import Money
from domain.restaurant_info import RestaurantInfo


# GRASP Pure Fabrication & SOLID DIP: implements CatalogClient over HTTP with timeouts.
class HttpCatalogClient(CatalogClient):
    def __init__(self, base_url: str, timeout: float) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def get_restaurant(self, restaurant_id: str, at: datetime) -> RestaurantInfo:
        data = self._get(restaurant_id)
        is_open = self._get(restaurant_id, "/open", {"at": at.isoformat()})["is_open"]
        return RestaurantInfo(
            id=data["id"],
            name=data["name"],
            district=data["district"],
            min_basket=Money(Decimal(data["min_basket"])),
            is_open=is_open,
        )

    def get_menu(self, restaurant_id: str) -> dict[str, MenuItemInfo]:
        return {
            row["id"]: MenuItemInfo(row["id"], row["name"], Money(Decimal(row["price"])), row["available"])
            for row in self._get(restaurant_id, "/menu")
        }

    def _get(self, restaurant_id: str, path: str = "", query: dict[str, str] | None = None) -> Any:
        try:
            response = self._http.get(f"/restaurants/{quote(restaurant_id, safe='')}{path}", params=query)
            if response.status_code == 404:
                raise RestaurantNotFoundError(f"There is no restaurant {restaurant_id}.")
            return response.raise_for_status().json()
        except (httpx.HTTPError, ValueError) as error:  # ValueError: the body is not JSON
            raise ServiceUnavailableError(
                "The restaurant service is not available now. Please try again later."
            ) from error
