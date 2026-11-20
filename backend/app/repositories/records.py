"""体調記録の DB 操作。すべての取得で user_id による絞り込みを行う（api-design 1-2）。"""

from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ConditionRecord


def list_records(db: Session, user_id: UUID, start: date, end: date) -> list[ConditionRecord]:
    """start 以上 end 未満の記録日の記録を、記録日時の昇順で返す。"""
    statement = (
        select(ConditionRecord)
        .where(
            ConditionRecord.user_id == user_id,
            ConditionRecord.record_date >= start,
            ConditionRecord.record_date < end,
        )
        .order_by(ConditionRecord.recorded_at)
    )
    return list(db.scalars(statement))


def get_record(db: Session, user_id: UUID, record_id: UUID) -> ConditionRecord | None:
    """本人の記録だけを返す。他ユーザーの記録は存在しない記録と同じく None になる。"""
    statement = select(ConditionRecord).where(
        ConditionRecord.id == record_id, ConditionRecord.user_id == user_id
    )
    return db.scalar(statement)


def count_records_on(db: Session, user_id: UUID, record_date: date) -> int:
    statement = select(func.count()).where(
        ConditionRecord.user_id == user_id, ConditionRecord.record_date == record_date
    )
    return db.scalar(statement) or 0
