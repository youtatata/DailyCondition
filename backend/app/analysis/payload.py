"""AI へ送信するデータの作成（docs/api-design.md 4-11）。集計は Python で行い、AI には計算させない。"""

from collections.abc import Sequence
from datetime import date, timedelta

from app.analysis.insights import build_insights, build_weather
from app.models import ConditionRecord, Symptom
from app.schemas.analysis import (
    AdviceCategory,
    AnalysisPayload,
    PayloadDay,
    PayloadPeriod,
)
from app.schemas.stats import Period, StatsOut
from app.services.stats import build_stats, period_ending

ANALYSIS_DAYS = 7
MIN_RECORDED_DAYS = 3


def analysis_periods(today: date) -> tuple[Period, Period]:
    """直近7日間と、その前の7日間を返す。"""
    current = period_ending(today, ANALYSIS_DAYS)
    previous = period_ending(current.start - timedelta(days=1), ANALYSIS_DAYS)
    return current, previous


def _to_payload_period(stats: StatsOut) -> PayloadPeriod:
    return PayloadPeriod(
        start=stats.period.start,
        end=stats.period.end,
        # 記録がない日は送らない（送信量の削減）
        daily=[
            PayloadDay(
                date=day.date,
                overall_avg=day.overall_avg,
                fatigue_avg=day.fatigue_avg,
                mood_avg=day.mood_avg,
                sleep_hours=day.sleep_hours,
                sleep_quality=day.sleep_quality,
            )
            for day in stats.daily
            if day.record_count > 0
        ],
        symptom_counts={symptom.name: symptom.count for symptom in stats.symptoms},
    )


def build_payload(
    records: Sequence[ConditionRecord],
    symptoms: Sequence[Symptom],
    today: date,
    *,
    previous_advice_categories: Sequence[AdviceCategory] = (),
) -> tuple[AnalysisPayload, int]:
    """送信データと、直近7日間の記録日数を返す。"""
    current, previous = analysis_periods(today)
    current_stats = build_stats(records, symptoms, current)
    previous_stats = build_stats(records, symptoms, previous)
    payload = AnalysisPayload(
        current_period=_to_payload_period(current_stats),
        previous_period=_to_payload_period(previous_stats),
        weather=build_weather(current_stats),
        insights=build_insights(current_stats, previous_stats),
        previous_advice_categories=list(previous_advice_categories),
    )
    return payload, current_stats.recorded_days
