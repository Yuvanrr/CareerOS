from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class CareerOSError(Exception):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    code = "internal_error"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code


class NotFoundError(CareerOSError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"


class ValidationError(CareerOSError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "validation_error"


class ConflictError(CareerOSError):
    status_code = status.HTTP_409_CONFLICT
    code = "conflict"


class ExternalServiceError(CareerOSError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    code = "external_service_error"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(CareerOSError)
    async def careeros_error_handler(_: Request, exc: CareerOSError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )
