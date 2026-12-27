import pytest

from errors import NotLoggedInError
from session import Role, Session


def test_new_session_has_no_user() -> None:
    session = Session()

    assert (session.role, session.user_id) == (None, None)
    with pytest.raises(NotLoggedInError):
        session.require(Role.CUSTOMER)


def test_require_gives_the_id_only_to_the_role_that_is_logged_in() -> None:
    session = Session()
    session.log_in(Role.OWNER, "R01")

    assert session.require(Role.OWNER) == "R01"
    with pytest.raises(NotLoggedInError):
        session.require(Role.COURIER)


def test_log_out_forgets_the_user() -> None:
    session = Session()
    session.log_in(Role.COURIER, "C01")

    session.log_out()

    assert (session.role, session.user_id) == (None, None)
