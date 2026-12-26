import pytest

from domain.address import Address
from domain.customer import Customer
from domain.errors import InvalidEmailError


def test_new_customer_has_an_empty_cart() -> None:
    address = Address("Kadıköy", "Moda Cad. 1")
    customer = Customer("ayse@example.com", "Ayşe", "Yılmaz", address)

    assert customer.email == "ayse@example.com"
    assert customer.address == address
    assert customer.cart.is_empty()


def test_email_without_at_sign_is_refused() -> None:  # BR-8
    with pytest.raises(InvalidEmailError):
        Customer("ayse.example.com", "Ayşe", "Yılmaz", Address("Kadıköy", "Moda Cad. 1"))
