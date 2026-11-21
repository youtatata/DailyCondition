"""Supabase Auth の管理 API（Secret Key を使用）。退会処理でのみ使う。"""

import logging
import urllib.error
import urllib.request
from collections.abc import Callable
from uuid import UUID

from app.core.config import get_settings

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT_SECONDS = 10
HTTP_NOT_FOUND = 404

AuthUserDeleter = Callable[[UUID], None]


class AuthUserDeletionError(Exception):
    """Supabase Auth のユーザーを削除できなかった。"""


def delete_auth_user(user_id: UUID) -> None:
    """ユーザーを削除する。関連データは DB の ON DELETE CASCADE で同時に削除される。"""
    settings = get_settings()
    if not settings.supabase_secret_key:
        raise AuthUserDeletionError("SUPABASE_SECRET_KEY is not set")

    url = f"{settings.supabase_url.rstrip('/')}/auth/v1/admin/users/{user_id}"
    request = urllib.request.Request(
        url, method="DELETE", headers={"apikey": settings.supabase_secret_key}
    )
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS):
            return
    except urllib.error.HTTPError as exc:
        # すでに削除済みなら、退会の目的は達成している
        if exc.code == HTTP_NOT_FOUND:
            return
        logger.warning("Supabase admin request failed: status=%s", exc.code)
        raise AuthUserDeletionError("request failed") from exc
    except OSError as exc:
        logger.warning("Supabase admin request failed: %s", type(exc).__name__)
        raise AuthUserDeletionError("request failed") from exc


def get_auth_user_deleter() -> AuthUserDeleter:
    """FastAPI の依存性注入用（テストでは偽物に差し替える）。"""
    return delete_auth_user
