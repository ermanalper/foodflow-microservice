class DomainError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class RestaurantNotFoundError(DomainError):
    pass


class MenuItemNotFoundError(DomainError):
    pass


class InvalidCredentialsError(DomainError):
    pass


class InvalidPriceError(DomainError):
    pass


class PersistenceError(DomainError):
    pass
