class DomainError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidEmailError(DomainError):
    pass


class UnknownDistrictError(DomainError):
    pass


class MissingAddressError(DomainError):
    pass


class CustomerExistsError(DomainError):
    pass


class MenuItemNotFoundError(DomainError):
    pass


class ItemNotInCartError(DomainError):
    pass


class ItemUnavailableError(DomainError):
    pass


class RestaurantClosedError(DomainError):
    pass


class MultipleRestaurantsError(DomainError):
    pass


class InvalidQuantityError(DomainError):
    pass


class EmptyCartError(DomainError):
    pass


class BelowMinimumBasketError(DomainError):
    pass


class PersistenceError(DomainError):
    pass


class CustomerNotFoundError(DomainError):
    pass


class RestaurantNotFoundError(DomainError):
    pass


class ServiceUnavailableError(DomainError):
    pass

class OrderNotFoundError(DomainError):
    pass


class InvalidPrepTimeError(DomainError):
    pass


class MissingRejectionReasonError(DomainError):
    pass


class InvalidStatusTransitionError(DomainError):
    pass