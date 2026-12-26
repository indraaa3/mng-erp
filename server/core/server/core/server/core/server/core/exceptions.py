class DomainError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class UnauthorizedError(DomainError):
    def __init__(self, message: str = "Akses tidak sah") -> None:
        super().__init__(message=message, status_code=401)


class ForbiddenError(DomainError):
    def __init__(self, message: str = "Izin tidak mencukupi") -> None:
        super().__init__(message=message, status_code=403)
