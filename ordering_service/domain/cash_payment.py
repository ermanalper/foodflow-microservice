from domain.payment_method import PaymentMethod


class CashPayment(PaymentMethod):
    def display_name(self) -> str:
        return "cash on delivery"
