class DomainError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class CourierNotFoundError(DomainError):
    pass


class InvalidCredentialsError(DomainError):
    pass


class CourierHasActiveJobError(DomainError):
    pass


class NotAssignedCourierError(DomainError):
    pass


class OrderStatusError(DomainError):
    pass


class UnknownDistrictError(DomainError):
    pass


class ServiceUnavailableError(DomainError):
    pass


class PersistenceError(DomainError):
    pass
