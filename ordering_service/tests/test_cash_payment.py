from domain.cash_payment import CashPayment


def test_display_name() -> None:
    assert CashPayment().display_name() == "cash on delivery"
