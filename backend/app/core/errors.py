from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "UNPROCESSABLE_CONTENT",
}


class AppError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message


class BadRequest(AppError):
    def __init__(self, message: str = "The request body is invalid."):
        super().__init__(400, message)


class Unauthorized(AppError):
    def __init__(self, message: str = "Authentication is required."):
        super().__init__(401, message)


class Forbidden(AppError):
    def __init__(
        self,
        message: str = "You do not have permission to perform this action.",
    ):
        super().__init__(403, message)


class NotFound(AppError):
    def __init__(self, message: str = "The requested resource was not found."):
        super().__init__(404, message)


class Conflict(AppError):
    def __init__(self, message: str):
        super().__init__(409, message)


class Unprocessable(AppError):
    def __init__(self, message: str):
        super().__init__(422, message)


def error_body(status: int, message: str) -> dict:
    return {
        "status": status,
        "error": ERROR_CODES.get(status, "ERROR"),
        "message": message,
    }


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status,
            content=error_body(exc.status, exc.message),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        first = exc.errors()[0]
        field = ".".join(str(p) for p in first["loc"] if p != "body")
        message = f"{field}: {first['msg']}" if field else first["msg"]
        return JSONResponse(
            status_code=400,
            content=error_body(400, message),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(exc.status_code, str(exc.detail)),
        )