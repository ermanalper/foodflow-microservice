import json
from pathlib import Path
from threading import Lock
from typing import Any

from domain.address import Address
from domain.cart import Cart
from domain.cart_line import CartLine
from domain.customer import Customer
from domain.errors import DomainError, PersistenceError
from domain.repositories.customer_repository import CustomerRepository


# GRASP Pure Fabrication & SOLID DIP: implements CustomerRepository with hand-written JSON mapping.
# Reads the file on every call, so a customer that was changed but not saved is simply lost.
class JsonCustomerRepository(CustomerRepository):
    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = Lock()  # FastAPI runs requests in separate threads. Mutex
        self._read()  # damaged file stops the service at start

    def get(self, email: str) -> Customer | None:
        with self._lock:
            return self._read().get(email)

    def save(self, customer: Customer) -> None:
        with self._lock:
            customers = self._read()
            customers[customer.email] = customer
            self._write(customers)

    def _read(self) -> dict[str, Customer]:
        try:
            text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}  # BR-18: missing state means "nothing yet"
        except (OSError, UnicodeDecodeError) as error:
            raise PersistenceError(f"Cannot read {self._path}: {error}") from error
        try:
            customers = [self._to_customer(data) for data in json.loads(text)["customers"]]
        except (KeyError, TypeError, ValueError, DomainError) as error:
            raise PersistenceError(f"The customer file {self._path} is damaged: {error!r}") from error
        by_email = {customer.email: customer for customer in customers}
        if len(by_email) != len(customers):
            raise PersistenceError(f"The customer file {self._path} is damaged: an email appears twice")
        return by_email

    def _write(self, customers: dict[str, Customer]) -> None:
        content = {"customers": [self._to_dict(customer) for customer in customers.values()]}
        # a temporary file is written first, so a failed write never leaves a half-written file
        temp = self._path.with_name(self._path.name + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
            temp.replace(self._path)
        except OSError as error:
            raise PersistenceError(f"Cannot write {self._path}: {error}") from error

    def _to_dict(self, customer: Customer) -> dict[str, Any]:
        return {
            "email": customer.email,
            "name": customer.name,
            "surname": customer.surname,
            "address": {"district": customer.address.district, "street": customer.address.street},
            "cart": {
                "restaurantId": customer.cart.restaurant_id,
                "lines": [{"itemId": line.item_id, "quantity": line.quantity} for line in customer.cart.lines],
            },
        }

    def _to_customer(self, data: dict[str, Any]) -> Customer:
        address = data["address"]
        cart = data["cart"]
        return Customer(
            email=data["email"],
            name=data["name"],
            surname=data["surname"],
            address=Address(district=address["district"], street=address["street"]),
            cart=Cart(cart["restaurantId"], [CartLine(line["itemId"], line["quantity"]) for line in cart["lines"]]),
        )
