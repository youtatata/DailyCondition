"""Supabase 無料プランの自動休止を防ぐ、定期実行専用の API。"""

from secrets import compare_digest

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.errors import not_found, unauthorized
from app.models import Symptom

router = APIRouter(prefix="/internal", include_in_schema=False)


@router.post("/keepalive", status_code=204)
def keepalive(
    x_keepalive_token: str = Header(default=""),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> Response:
    """合言葉が正しいときだけ、利用者のデータを含まない症状マスタを1件読む。"""
    if not settings.keepalive_token:
        raise not_found()
    if not compare_digest(x_keepalive_token.encode(), settings.keepalive_token.encode()):
        raise unauthorized()

    db.execute(select(Symptom.id).limit(1)).first()
    return Response(status_code=204)
