"""Global exception handlers.

Mọi lỗi trả về client theo định dạng chuẩn (SRS):

    {
      "error": {
        "code": "VALIDATION_ERROR" | "INTERNAL_SERVER_ERROR" | ...,
        "message": "Chi tiết lỗi",
        "details": {...} | {}
      }
    }
"""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """Lỗi nghiệp vụ có mã lỗi riêng, status HTTP và details tùy chọn.

    Dùng khi module cần trả mã lỗi đặc thù (ví dụ `FANOUT_NOT_FOUND`)
    thay vì mã mặc định suy ra từ HTTP status.
    """

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any | None = None,
) -> JSONResponse:
    """Tạo JSONResponse theo đúng format lỗi chuẩn."""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": jsonable_encoder(details) if details is not None else {},
            }
        },
    )


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    """Handler cho lỗi nghiệp vụ chủ động (ApiError)."""
    return error_response(
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """422 - Request body/query/path không hợp lệ.

    Không trả lại giá trị `input` của client để tránh lộ dữ liệu nhạy cảm.
    """
    errors = [
        {
            "field": ".".join(str(part) for part in err.get("loc", ())),
            "message": err.get("msg"),
            "type": err.get("type"),
        }
        for err in exc.errors()
    ]
    return error_response(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Dữ liệu đầu vào không hợp lệ.",
        details={"errors": errors},
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Chuẩn hóa HTTPException (404 route không tồn tại, 405, raise HTTPException...)."""
    try:
        code = HTTPStatus(exc.status_code).phrase.upper().replace(" ", "_")
    except ValueError:
        code = "HTTP_ERROR"

    if isinstance(exc.detail, str):
        message, details = exc.detail, None
    else:
        message, details = "Lỗi HTTP.", exc.detail

    return error_response(exc.status_code, code, message, details)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """500 - Lỗi chưa được xử lý. Ghi log đầy đủ, không lộ stack trace ra client."""
    logger.exception("Unhandled exception at %s %s", request.method, request.url.path)
    return error_response(
        status_code=500,
        code="INTERNAL_SERVER_ERROR",
        message="Đã xảy ra lỗi hệ thống. Vui lòng thử lại sau.",
        details=None,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Đăng ký toàn bộ exception handlers vào FastAPI app."""
    app.add_exception_handler(ApiError, api_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)

