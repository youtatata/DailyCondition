"""AI分析結果の DB 操作。すべて user_id で絞り込む。"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AiAnalysis


def get_latest_analysis(db: Session, user_id: UUID) -> AiAnalysis | None:
    statement = (
        select(AiAnalysis)
        .where(AiAnalysis.user_id == user_id)
        .order_by(AiAnalysis.analysis_date.desc())
        .limit(1)
    )
    return db.scalar(statement)
