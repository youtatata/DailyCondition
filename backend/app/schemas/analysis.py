"""AI分析の入出力（docs/api-design.md 3-4、4-9〜4-11）。"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StrictBool, field_serializer, field_validator

from app.core.dates import JST

AnalysisBlockReason = Literal["ALREADY_RUN_TODAY", "INSUFFICIENT_DATA"]
WeatherKind = Literal["晴れ", "曇り", "雨"]
AdviceCategory = Literal["睡眠", "休息", "軽い運動", "気分転換", "生活リズム"]


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent: StrictBool

    @field_validator("consent")
    @classmethod
    def _require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("送信内容への同意が必要です")
        return value


class Weather(BaseModel):
    """1週間の体調を天気で表したもの（前半・後半）。"""

    first: WeatherKind
    second: WeatherKind


class Suggestion(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    category: AdviceCategory
    reason: str
    action: str
    timing: str


class AnalysisOut(BaseModel):
    id: UUID
    period_start: date
    period_end: date
    headline: str | None
    weather: Weather | None
    summary: str
    findings: list[str]
    suggestions: list[Suggestion]
    # 以前の形式（提案が1文）で保存された結果にだけ入る
    suggestion: str | None
    created_at: datetime

    @field_serializer("created_at")
    def _to_jst(self, value: datetime) -> datetime:
        return value.astimezone(JST)


# ========== AI へ送信するデータ ==========
# 自由記述・症状メモ・ユーザーID・メールアドレス・記録の時刻は、項目自体を持たせない
class PayloadDay(BaseModel):
    date: date
    overall_avg: float | None
    fatigue_avg: float | None
    mood_avg: float | None
    sleep_hours: float | None
    sleep_quality: int | None


class PayloadPeriod(BaseModel):
    start: date
    end: date
    daily: list[PayloadDay]
    symptom_counts: dict[str, int]


class AnalysisPayload(BaseModel):
    current_period: PayloadPeriod
    previous_period: PayloadPeriod
    weather: Weather | None
    insights: list[str]
    previous_advice_categories: list[AdviceCategory]


class AnalysisStatusOut(BaseModel):
    latest: AnalysisOut | None
    can_run: bool
    reason: AnalysisBlockReason | None
    recorded_days: int
    payload_preview: AnalysisPayload | None
