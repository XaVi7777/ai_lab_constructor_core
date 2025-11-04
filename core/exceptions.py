"""Custom exceptions for the application."""


class AppException(Exception):
    """Base exception for all application exceptions."""

    def __init__(self, message: str = "An error occurred", status_code: int = 500) -> None:
        """
        Initialize exception.

        Args:
            message: Error message
            status_code: HTTP status code
        """
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(AppException):
    """Validation error exception."""

    def __init__(self, message: str = "Validation error") -> None:
        super().__init__(message, status_code=422)


class NotFoundError(AppException):
    """Resource not found exception."""

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status_code=404)


class UnauthorizedError(AppException):
    """Unauthorized access exception."""

    def __init__(self, message: str = "Unauthorized") -> None:
        super().__init__(message, status_code=401)


class ForbiddenError(AppException):
    """Forbidden access exception."""

    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(message, status_code=403)


class ConflictError(AppException):
    """Conflict exception (e.g., duplicate resource)."""

    def __init__(self, message: str = "Conflict") -> None:
        super().__init__(message, status_code=409)
