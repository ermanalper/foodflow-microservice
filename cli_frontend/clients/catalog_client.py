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


    def login_owner(self, restaurant_id: str, pin: str) -> str:
        answer = self._request("POST", "/owners/login", body={"restaurant_id": restaurant_id, "pin": pin})
        return str(answer["restaurant_id"])
    

    def add_menu_item(self, restaurant_id: str, name: str, category: str, price: str) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/restaurants/{quote(restaurant_id, safe='')}/menu",
            body={"name": name, "category": category, "price": price},
        )
    

    def update_menu_item(self, restaurant_id: str, item_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/restaurants/{quote(restaurant_id, safe='')}/menu/{quote(item_id, safe='')}",
            body=changes,
        )