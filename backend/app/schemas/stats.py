"""グラフ用の集計の出力（docs/api-design.md 4-8）。"""

from datetime import date

from pydantic import BaseModel


class Period(BaseModel):
    start: date
    end: date


class DailyStat(BaseModel):
    """1日分の集計。記録がない日は値がすべて null（グラフで欠けている日を表すため）。"""

    date: date
    record_count: int
    overall_avg: float | None
    fatigue_avg: float | None
    mood_avg: float | None
    sleep_hours: float | None
    sleep_quality: int | None


class SymptomCount(BaseModel):
    symptom_id: int
    name: str
    count: int


class StatsOut(BaseModel):
    period: Period
    recorded_days: int
    daily: list[DailyStat]
    symptoms: list[SymptomCount]
