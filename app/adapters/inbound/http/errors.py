"""Map internal errors to stable, non-sensitive HTTP responses."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.errors import ApplicationError
from app.domain.exceptions import InvalidBusinessData, ResourceNotFound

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
