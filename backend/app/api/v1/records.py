"""体調記録 API（docs/api-design.md 4-3〜4-7）。"""

from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.dates import to_jst_date
from app.core.db import get_db
from app.core.errors import AppError, not_found, validation_error
from app.core.security import get_current_user_id
from app.models import ConditionRecord, RecordSymptom
from app.repositories.records import count_records_on, get_record, list_records
from app.repositories.symptoms import list_symptoms
from app.schemas.record import RecordInput, RecordListOut, RecordOut, RecordSymptomInput

DAILY_RECORD_LIMIT = 10
MONTH_PATTERN = r"^\d{4}-\d{2}$"
MONTHS_PER_YEAR = 12

router = APIRouter(prefix="/records", tags=["records"])


# ========== 処理の部品 ==========
def _month_range(month: str) -> tuple[date, date]:
    """'YYYY-MM' を、その月の初日と翌月の初日に変換する。"""
    year, month_number = (int(part) for part in month.split("-"))
    if not 1 <= month_number <= MONTHS_PER_YEAR:
        raise validation_error([{"field": "month", "message": "存在しない月です"}])
    start = date(year, month_number, 1)
    if month_number == MONTHS_PER_YEAR:
        return start, date(year + 1, 1, 1)
    return start, date(year, month_number + 1, 1)


def _check_symptoms(db: Session, symptoms: list[RecordSymptomInput]) -> None:
    """症状マスタに存在するか、メモ必須の症状（その他）にメモがあるかを確認する。"""
    master = {symptom.id: symptom for symptom in list_symptoms(db)}
    errors: list[dict[str, str]] = []
    for index, item in enumerate(symptoms):
        symptom = master.get(item.symptom_id)
        if symptom is None:
            errors.append({"field": f"symptoms.{index}.symptom_id", "message": "存在しない症状です"})
        elif symptom.requires_note and item.note is None:
            errors.append(
                {
                    "field": f"symptoms.{index}.note",
                    "message": f"「{symptom.name}」を選んだ場合は内容を入力してください",
                }
            )
    if errors:
        raise validation_error(errors)


def _check_daily_limit(db: Session, user_id: UUID, record_date: date) -> None:
    if count_records_on(db, user_id, record_date) >= DAILY_RECORD_LIMIT:
        raise AppError(
            409,
            "DAILY_RECORD_LIMIT",
            f"1日に記録できるのは{DAILY_RECORD_LIMIT}件までです",
        )


def _get_own_record(db: Session, user_id: UUID, record_id: UUID) -> ConditionRecord:
    record = get_record(db, user_id, record_id)
    if record is None:
        raise not_found()
    return record


def _apply_input(record: ConditionRecord, body: RecordInput) -> None:
    """記録の全項目を入力値で置き換える（症状以外）。"""
    for field, value in body.model_dump(exclude={"symptoms"}).items():
        setattr(record, field, value)


def _to_symptom_rows(body: RecordInput) -> list[RecordSymptom]:
    return [RecordSymptom(**symptom.model_dump()) for symptom in body.symptoms]


def _save(db: Session, record: ConditionRecord) -> RecordOut:
    db.commit()
    db.refresh(record)  # 生成列（record_date）・DB の既定値を読み直す
    return RecordOut.model_validate(record)


# ========== API ==========
@router.get("", response_model=RecordListOut)
def get_records(
    month: str | None = Query(default=None, pattern=MONTH_PATTERN, description="YYYY-MM"),
    target_date: date | None = Query(default=None, alias="date", description="YYYY-MM-DD"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> RecordListOut:
    """月または日を指定して記録を取得する（どちらか一方のみ）。"""
    if (month is None) == (target_date is None):
        raise validation_error(
            [{"field": "month", "message": "month と date のどちらか一方を指定してください"}]
        )
    if target_date is not None:
        start, end = target_date, target_date + timedelta(days=1)
    else:
        start, end = _month_range(month)  # type: ignore[arg-type]  # 上の判定で month は必ずある
    items = [RecordOut.model_validate(r) for r in list_records(db, user_id, start, end)]
    return RecordListOut(items=items)


@router.post("", response_model=RecordOut, status_code=201)
def create_record(
    body: RecordInput,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> RecordOut:
    _check_symptoms(db, body.symptoms)
    _check_daily_limit(db, user_id, to_jst_date(body.recorded_at))

    record = ConditionRecord(user_id=user_id, symptoms=_to_symptom_rows(body))
    _apply_input(record, body)
    db.add(record)
    return _save(db, record)


@router.get("/{record_id}", response_model=RecordOut)
def get_record_detail(
    record_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> RecordOut:
    return RecordOut.model_validate(_get_own_record(db, user_id, record_id))


@router.put("/{record_id}", response_model=RecordOut)
def update_record(
    record_id: UUID,
    body: RecordInput,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> RecordOut:
    """全項目を置き換える。症状は全削除してから登録し直す。"""
    record = _get_own_record(db, user_id, record_id)
    _check_symptoms(db, body.symptoms)
    new_date = to_jst_date(body.recorded_at)
    if new_date != record.record_date:
        _check_daily_limit(db, user_id, new_date)

    _apply_input(record, body)
    # created_at と同じく DB サーバーの時計を使う（アプリと DB で時計がずれていても前後関係が崩れない）
    record.updated_at = func.clock_timestamp()  # type: ignore[assignment]
    record.symptoms.clear()
    db.flush()  # 同じ症状を登録し直せるよう、先に削除を DB に反映する
    record.symptoms.extend(_to_symptom_rows(body))
    return _save(db, record)


@router.delete("/{record_id}", status_code=204)
def delete_record(
    record_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> Response:
    """記録を削除する。症状は DB の CASCADE で同時に削除される。"""
    db.delete(_get_own_record(db, user_id, record_id))
    db.commit()
    return Response(status_code=204)
