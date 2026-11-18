"""エラーレスポンスの共通化（docs/api-design.md 1-3）。

すべてのエラーを次の形式で返す:
    {"error": {"code": "...", "message": "...", "details": [...]}}
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

# 入力エラーの項目名から除外する、FastAPI が付ける位置情報
_LOCATION_PREFIXES = {"body", "query", "path", "header"}


class AppError(Exception):
    """アプリケーションで意図的に返すエラー。"""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.headers = headers


def unauthorized() -> AppError:
    return AppError(
        401,
        "UNAUTHORIZED",
        "ログインが必要です。再度ログインしてください",
        headers={"WWW-Authenticate": "Bearer"},
    )


def not_found() -> AppError:
    return AppError(404, "NOT_FOUND", "対象のデータが見つかりません")


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return JSONResponse(status_code=status_code, content={"error": error}, headers=headers)


def _field_name(location: tuple[Any, ...]) -> str:
    parts = [str(part) for part in location if part not in _LOCATION_PREFIXES]
    return ".".join(parts)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return _error_response(exc.status_code, exc.code, exc.message, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"field": _field_name(tuple(err["loc"])), "message": err["msg"]} for err in exc.errors()
        ]
        return _error_response(422, "VALIDATION_ERROR", "入力内容に誤りがあります", details)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return _error_response(404, "NOT_FOUND", "対象のデータが見つかりません")
        return _error_response(exc.status_code, "HTTP_ERROR", str(exc.detail), headers=exc.headers)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unexpected error", exc_info=exc)
        return _error_response(500, "INTERNAL_ERROR", "サーバーでエラーが発生しました")
