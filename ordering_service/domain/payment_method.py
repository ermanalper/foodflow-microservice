from typing import Protocol


class PaymentMethod(Protocol):
    def display_name(self) -> str: ...
