"""症状マスタの DB 操作。マスタは全ユーザー共通のため user_id による絞り込みは不要。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Symptom


def list_symptoms(db: Session) -> list[Symptom]:
    return list(db.scalars(select(Symptom).order_by(Symptom.sort_order)))
