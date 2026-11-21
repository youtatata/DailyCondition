"""ログイン中のユーザー自身に関する API（docs/api-design.md 4-12）。"""

from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.core.errors import AppError
from app.core.security import get_current_user_id
from app.core.supabase_admin import (
    AuthUserDeleter,
    AuthUserDeletionError,
    get_auth_user_deleter,
)

router = APIRouter(prefix="/me", tags=["me"])


@router.delete("", status_code=204)
def delete_me(
    user_id: UUID = Depends(get_current_user_id),
    delete_user: AuthUserDeleter = Depends(get_auth_user_deleter),
) -> Response:
    """退会。トークンの本人だけを削除する（対象のユーザーはリクエストから指定できない）。"""
    try:
        delete_user(user_id)
    except AuthUserDeletionError as exc:
        raise AppError(
            500, "INTERNAL_ERROR", "退会処理に失敗しました。時間をおいて再度お試しください"
        ) from exc
    return Response(status_code=204)
