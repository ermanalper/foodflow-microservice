from enum import Enum

from errors import NotLoggedInError


class Role(Enum):
    CUSTOMER = "customer"
    OWNER = "restaurant owner"
    COURIER = "courier"


# The user id is the customer's email, the owner's restaurant id or the courier id
class Session:
    def __init__(self) -> None:
        self._role: Role | None = None
        self._user_id: str | None = None

    @property
    def role(self) -> Role | None:
        return self._role

    @property
    def user_id(self) -> str | None:
        return self._user_id

    def log_in(self, role: Role, user_id: str) -> None:
        self._role = role
        self._user_id = user_id

    def log_out(self) -> None:
        self._role = None
        self._user_id = None

    def require(self, role: Role) -> str:
        if self._role is not role or self._user_id is None:
            raise NotLoggedInError(f"Please log in as a {role.value} first.")
        return self._user_id
