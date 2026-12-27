class ServiceError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotLoggedInError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
