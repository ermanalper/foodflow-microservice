from decimal import Decimal

from domain.money import Money
from domain.order_line import OrderLine


def test_line_total() -> None:
    line = OrderLine("M1", "Adana Kebap", Money(Decimal("45.50")), 3)
    assert line.line_total() == Money(Decimal("136.50"))
