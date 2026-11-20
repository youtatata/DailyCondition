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

VALIDATION_ERROR_MESSAGE = "入力内容に誤りがあります"
_DEFAULT_FIELD_MESSAGE = "値の形式が正しくありません"

# Pydantic のエラー種別ごとの日本語メッセージ（{} には Pydantic が返す制約値が入る）
_FIELD_MESSAGES = {
    "missing": "必須項目です",
    "greater_than_equal": "{ge}以上の値を指定してください",
    "less_than_equal": "{le}以下の値を指定してください",
    "multiple_of": "{multiple_of}刻みで指定してください",
    "string_too_long": "{max_length}文字以内で入力してください",
    "too_long": "{max_length}件以内で指定してください",
    "literal_error": "選択肢の中から指定してください",
    "extra_forbidden": "指定できない項目です",
    "timezone_aware": "タイムゾーン付きの日時を指定してください",
    "string_pattern_mismatch": "形式が正しくありません",
}


class AppError(Exception):
    """アプリケーションで意図的に返すエラー。"""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        headers: dict[str, str] | None = None,
        details: list[dict[str, str]] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.headers = headers
        self.details = details


def unauthorized() -> AppError:
    return AppError(
        401,
        "UNAUTHORIZED",
        "ログインが必要です。再度ログインしてください",
        headers={"WWW-Authenticate": "Bearer"},
    )


def not_found() -> AppError:
    return AppError(404, "NOT_FOUND", "対象のデータが見つかりません")


def validation_error(details: list[dict[str, str]]) -> AppError:
    """DB の内容を見て判定する入力エラー（存在しない症状など）。形式は Pydantic の入力エラーと同じ。"""
    return AppError(422, "VALIDATION_ERROR", VALIDATION_ERROR_MESSAGE, details=details)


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


def _field_message(error: dict[str, Any]) -> str:
    ctx = error.get("ctx") or {}
    if error["type"] == "value_error" and "error" in ctx:
        return str(ctx["error"])  # アプリの検証処理（field_validator）で書いた日本語メッセージ
    template = _FIELD_MESSAGES.get(error["type"])
    if template is None:
        return _DEFAULT_FIELD_MESSAGE
    return template.format(**ctx)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return _error_response(
            exc.status_code, exc.code, exc.message, details=exc.details, headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"field": _field_name(tuple(err["loc"])), "message": _field_message(err)}
            for err in exc.errors()
        ]
        return _error_response(422, "VALIDATION_ERROR", VALIDATION_ERROR_MESSAGE, details)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return _error_response(404, "NOT_FOUND", "対象のデータが見つかりません")
        return _error_response(exc.status_code, "HTTP_ERROR", str(exc.detail), headers=exc.headers)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unexpected error", exc_info=exc)
        return _error_response(500, "INTERNAL_ERROR", "サーバーでエラーが発生しました")
