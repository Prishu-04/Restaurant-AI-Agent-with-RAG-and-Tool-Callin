"""Map internal errors to stable, non-sensitive HTTP responses."""

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import ApplicationError
from app.domain.exceptions import InvalidBusinessData, PermissionDenied, ResourceNotFound

logger = logging.getLogger("restaurant_api.errors")


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(InvalidBusinessData)
    async def invalid_business_data_handler(
        request: Request, _error: InvalidBusinessData
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {"code": "invalid_business_data", "message": "The request is invalid."},
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(PermissionDenied)
    async def permission_denied_handler(request: Request, _error: PermissionDenied) -> JSONResponse:
        return JSONResponse(
            status_code=403,
            content={
                "error": {
                    "code": "forbidden",
                    "message": "This staff role cannot perform this action.",
                },
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(HTTPException)
    async def http_error_handler(request: Request, error: HTTPException) -> JSONResponse:
        detail = error.detail if isinstance(error.detail, dict) else {}
        code = str(detail.get("code") or _http_code(error.status_code))
        message = str(detail.get("message") or "The request could not be completed.")
        return JSONResponse(
            status_code=error.status_code,
            headers=error.headers,
            content={
                "error": {"code": code, "message": message},
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(request: Request, error: SQLAlchemyError) -> JSONResponse:
        logger.error(
            "database_request_error",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "error_type": type(error).__name__,
            },
        )
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "code": "database_unavailable",
                    "message": "The service is temporarily unavailable.",
                },
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(ResourceNotFound)
    async def resource_not_found_handler(
        request: Request, _error: ResourceNotFound
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={
                "error": {"code": "not_found", "message": "The requested record was not found."},
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(ApplicationError)
    async def application_error_handler(request: Request, error: ApplicationError) -> JSONResponse:
        return JSONResponse(
            status_code=error.status_code,
            content={
                "error": {"code": error.code, "message": error.public_message},
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, _error: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {"code": "invalid_request", "message": "Request validation failed."},
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, error: Exception) -> JSONResponse:
        logger.error(
            "unhandled_request_error",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "error_type": type(error).__name__,
            },
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {"code": "internal_error", "message": "An internal error occurred."},
                "request_id": getattr(request.state, "request_id", None),
            },
        )


def _http_code(status_code: int) -> str:
    return {
        400: "invalid_request",
        401: "unauthorized",
        403: "forbidden",
        404: "not_found",
        409: "conflict",
        410: "expired",
        413: "request_too_large",
        422: "invalid_request",
        429: "rate_limited",
        503: "service_unavailable",
    }.get(status_code, "request_failed")
