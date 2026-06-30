"""Domain-level exceptions.

Services raise these framework-agnostic errors instead of HTTP exceptions, keeping the
business layer decoupled from FastAPI. A single handler in ``app.main`` maps each to the
appropriate HTTP status code.
"""


class AppError(Exception):
    status_code: int = 400
    detail: str = "Application error"

    def __init__(self, detail: str | None = None) -> None:
        if detail is not None:
            self.detail = detail
        super().__init__(self.detail)


class BadRequestError(AppError):
    status_code = 400
    detail = "Bad request"


class AuthenticationError(AppError):
    status_code = 401
    detail = "Authentication failed"


class PermissionDeniedError(AppError):
    status_code = 403
    detail = "Permission denied"


class NotFoundError(AppError):
    status_code = 404
    detail = "Resource not found"


class ConflictError(AppError):
    status_code = 409
    detail = "Conflict"
