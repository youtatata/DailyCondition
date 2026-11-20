"""体調記録の入出力（docs/api-design.md 3-1〜3-3）。"""

from datetime import date, datetime, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
)

from app.core.dates import JST, now_jst

# 値の範囲（企画書 3-2）
OVERALL_MAX = 3
FIVE_LEVEL_MAX = 5
SEVERITY_MAX = 3
MAX_SLEEP_HOURS = 24
SLEEP_HOURS_STEP = 0.5
MAX_NOTE_LENGTH = 1000
MAX_SYMPTOM_NOTE_LENGTH = 100
MAX_SYMPTOMS = 6

# 記録日時の許容範囲。端末の時計のずれを考慮して、少し先の時刻までは受け付ける
MIN_RECORDED_AT = datetime(2000, 1, 1, tzinfo=JST)
FUTURE_TOLERANCE = timedelta(minutes=5)

Duration = Literal["short", "half_day", "all_day"]


def _blank_to_none(value: Any) -> Any:
    """前後の空白を除去し、空文字は null として扱う（api-design 1章）。"""
    if isinstance(value, str):
        return value.strip() or None
    return value


OptionalText = Annotated[str | None, BeforeValidator(_blank_to_none)]


# ========== 入力 ==========
class RecordSymptomInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symptom_id: int
    severity: int = Field(ge=1, le=SEVERITY_MAX)
    duration: Duration | None = None
    note: OptionalText = Field(default=None, max_length=MAX_SYMPTOM_NOTE_LENGTH)


class RecordInput(BaseModel):
    """作成・更新で共通のリクエスト。症状の存在確認・メモ必須の判定は DB を見て API 側で行う。"""

    model_config = ConfigDict(extra="forbid")

    recorded_at: AwareDatetime
    overall: int = Field(ge=1, le=OVERALL_MAX)
    fatigue: int = Field(ge=1, le=FIVE_LEVEL_MAX)
    mood: int = Field(ge=1, le=FIVE_LEVEL_MAX)
    sleep_hours: float | None = Field(
        default=None, ge=0, le=MAX_SLEEP_HOURS, multiple_of=SLEEP_HOURS_STEP
    )
    sleep_quality: int | None = Field(default=None, ge=1, le=FIVE_LEVEL_MAX)
    note: OptionalText = Field(default=None, max_length=MAX_NOTE_LENGTH)
    symptoms: list[RecordSymptomInput] = Field(default_factory=list, max_length=MAX_SYMPTOMS)

    @field_validator("recorded_at")
    @classmethod
    def _check_recorded_at(cls, value: datetime) -> datetime:
        if value < MIN_RECORDED_AT:
            raise ValueError("2000年1月1日以降の日時を指定してください")
        if value > now_jst() + FUTURE_TOLERANCE:
            raise ValueError("未来の日時は指定できません")
        return value

    @field_validator("symptoms")
    @classmethod
    def _check_duplicate_symptoms(cls, value: list[RecordSymptomInput]) -> list[RecordSymptomInput]:
        symptom_ids = [symptom.symptom_id for symptom in value]
        if len(symptom_ids) != len(set(symptom_ids)):
            raise ValueError("同じ症状は1回だけ指定してください")
        return value


# ========== 出力 ==========
class RecordSymptomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    symptom_id: int
    severity: int
    duration: Duration | None
    note: str | None


class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    recorded_at: datetime
    record_date: date
    overall: int
    fatigue: int
    mood: int
    sleep_hours: float | None
    sleep_quality: int | None
    note: str | None
    symptoms: list[RecordSymptomOut]
    created_at: datetime
    updated_at: datetime

    @field_serializer("recorded_at", "created_at", "updated_at")
    def _to_jst(self, value: datetime) -> datetime:
        """レスポンスの日時は日本時間（+09:00）で返す。"""
        return value.astimezone(JST)


class RecordListOut(BaseModel):
    items: list[RecordOut]
