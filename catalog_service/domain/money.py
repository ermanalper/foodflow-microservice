from dataclasses import dataclass
from decimal import Decimal


# Accepts negative amounts, so MenuItem can refuse them with InvalidPriceError (BR-1)
@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str = "TRY"

    def is_positive(self) -> bool:
        return self.amount > 0
