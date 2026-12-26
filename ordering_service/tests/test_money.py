from decimal import Decimal
import pytest

from domain.money import Money



def test_default_currency_is_try() -> None:
    m = Money(Decimal("100.00"))
    assert m.amount == Decimal("100.00")
    assert m.currency == "TRY"


def test_custom_currency() -> None:
    m = Money(Decimal("25.50"), "USD")
    assert m.amount == Decimal("25.50")
    assert m.currency == "USD"


def test_zero_amount_allowed() -> None:
    assert Money(Decimal("0")).amount == Decimal("0")


def test_negative_amount_raises_value_error() -> None:
    with pytest.raises(ValueError):
        Money(Decimal("-15.75"))



def test_equality_same_amount_and_currency() -> None:
    assert Money(Decimal("10.00"), "TRY") == Money(Decimal("10.00"), "TRY")


def test_equality_decimal_trailing_zeros() -> None:
    assert Money(Decimal("10.0")) == Money(Decimal("10.00"))


def test_inequality_different_amount() -> None:
    assert Money(Decimal("10.00")) != Money(Decimal("20.00"))


def test_inequality_different_currency() -> None:
    assert Money(Decimal("10.00"), "TRY") != Money(Decimal("10.00"), "USD")


def test_hashable_in_set_and_dict() -> None:
    m1 = Money(Decimal("29.00"), "TRY")
    m2 = Money(Decimal("29.00"), "TRY")
    m3 = Money(Decimal("29.00"), "EUR")

    assert hash(m1) == hash(m2)
    assert len({m1, m2, m3}) == 2



def test_add_same_currency() -> None:
    m1 = Money(Decimal("10.10"))
    m2 = Money(Decimal("20.20"))
    assert m1 + m2 == Money(Decimal("30.30"))


def test_add_decimal_precision() -> None:
    assert Money(Decimal("0.10")) + Money(Decimal("0.20")) == Money(Decimal("0.30"))


def test_add_zero() -> None:
    m = Money(Decimal("42.50"))
    assert m + Money(Decimal("0")) == m


def test_add_different_currency_raises_value_error() -> None:
    m_try = Money(Decimal("10.00"), "TRY")
    m_usd = Money(Decimal("10.00"), "USD")
    with pytest.raises(ValueError):
        _ = m_try + m_usd



def test_multiply_by_int_quantity() -> None:
    unit_price = Money(Decimal("45.50"))
    assert unit_price * 3 == Money(Decimal("136.50"))


def test_multiply_by_zero() -> None:
    unit_price = Money(Decimal("45.50"))
    assert unit_price * 0 == Money(Decimal("0.00"))



def test_comparisons_same_currency() -> None:
    small = Money(Decimal("50.00"))
    same = Money(Decimal("50.00"))
    large = Money(Decimal("100.00"))

    assert small < large
    assert small <= large
    assert small <= same
    assert large > small
    assert large >= small
    assert large >= Money(Decimal("100.0"))
    assert not (large < small)
    assert not (small > large)


@pytest.mark.parametrize(
    "op",
    [
        lambda a, b: a < b,
        lambda a, b: a <= b,
        lambda a, b: a > b,
        lambda a, b: a >= b,
    ],
)
def test_comparisons_different_currency_raises_value_error(op) -> None:
    m_try = Money(Decimal("10.00"), "TRY")
    m_usd = Money(Decimal("10.00"), "USD")
    with pytest.raises(ValueError):
        op(m_try, m_usd)