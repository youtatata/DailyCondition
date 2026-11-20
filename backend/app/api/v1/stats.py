"""グラフ用の集計 API（docs/api-design.md 4-8）。"""

from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dates import now_jst
from app.core.db import get_db
from app.core.errors import validation_error
from app.core.security import get_current_user_id
from app.repositories.records import list_records
from app.repositories.symptoms import list_symptoms
from app.schemas.stats import StatsOut
from app.services.stats import build_stats, period_ending

ALLOWED_DAYS = (7, 30)
DEFAULT_DAYS = 7

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=StatsOut)
def get_stats(
    # クエリは文字列で届くため int で受け取り、許可する値かを確認する（Literal では "30" が通らない）
    days: int = Query(default=DEFAULT_DAYS, description="集計期間（今日を含む直近N日）。7 または 30"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> StatsOut:
    if days not in ALLOWED_DAYS:
        raise validation_error([{"field": "days", "message": "7 または 30 を指定してください"}])
    period = period_ending(now_jst().date(), days)
    records = list_records(db, user_id, period.start, period.end + timedelta(days=1))
    return build_stats(records, list_symptoms(db), period)
