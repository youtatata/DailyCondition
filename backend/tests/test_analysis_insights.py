"""AI分析の比較結果・体調天気のテスト。DB にも Gemini にも接続しない。"""

from datetime import date, datetime, timedelta
from typing import Any

import pytest

from app.analysis.insights import build_insights, build_weather
from app.analysis.payload import analysis_periods
from app.core.dates import JST
from app.models import ConditionRecord
from app.schemas.analysis import Weather
from app.schemas.stats import StatsOut
from app.services.stats import build_stats

TODAY = date(2026, 11, 15)  # 日曜日
GOOD = {"overall": 3, "fatigue": 1, "mood": 5}
NORMAL = {"overall": 2, "fatigue": 3, "mood": 3}
BAD = {"overall": 1, "fatigue": 5, "mood": 1}


def _record(day: date, **values: Any) -> ConditionRecord:
    merged = {**NORMAL, "sleep_hours": None, "sleep_quality": None, **values}
    return ConditionRecord(
        recorded_at=datetime(day.year, day.month, day.day, 8, tzinfo=JST),
        record_date=day,
        symptoms=[],
        **merged,
    )


def _ago(days: int, **values: Any) -> ConditionRecord:
    return _record(TODAY - timedelta(days=days), **values)


def _stats(*records: ConditionRecord) -> tuple[StatsOut, StatsOut]:
    current, previous = analysis_periods(TODAY)
    return build_stats(records, [], current), build_stats(records, [], previous)


# ========== 比較結果 ==========
def test_sleep_hours_are_compared_with_fatigue_and_mood() -> None:
    insights = build_insights(
        *_stats(
            _ago(0, fatigue=2, sleep_hours=7.0),
            _ago(1, fatigue=3, sleep_hours=8.0),
            _ago(2, fatigue=4, sleep_hours=6.9),
            _ago(3, fatigue=5, sleep_hours=5.0),
        )
    )

    expected = "疲労度の平均は、睡眠7時間以上の日（2日）が2.5、睡眠7時間未満の日（2日）が4.5"
    assert expected in insights
    # 気分は全日同じなので比較を出さない
    assert not any(text.startswith("気分の平均は、睡眠7時間") for text in insights)


def test_comparison_needs_enough_days_in_both_groups() -> None:
    insights = build_insights(
        *_stats(
            _ago(0, fatigue=1, sleep_hours=8.0),
            _ago(1, fatigue=5, sleep_hours=5.0),
            _ago(2, fatigue=5, sleep_hours=5.0),
        )
    )

    assert not any("睡眠7時間" in text for text in insights)


def test_weeks_are_compared() -> None:
    current = [_ago(days, fatigue=2) for days in range(3)]
    previous = [_ago(days, fatigue=4) for days in range(7, 10)]

    insights = build_insights(*_stats(*current, *previous))

    assert "疲労度の平均は、直近7日間（3日）が2.0、その前の7日間（3日）が4.0" in insights


def test_weekdays_and_weekends_are_compared() -> None:
    weekend = [_ago(0, fatigue=1), _ago(1, fatigue=1)]
    weekday = [_ago(2, fatigue=4), _ago(3, fatigue=4)]

    insights = build_insights(*_stats(*weekend, *weekday))

    assert "疲労度の平均は、平日（2日）が4.0、土日（2日）が1.0" in insights


def test_best_day_is_found_only_when_days_differ() -> None:
    same = [_ago(days) for days in range(3)]
    assert build_insights(*_stats(*same)) == []

    different = [_ago(0), _ago(1), _ago(2, **GOOD, sleep_hours=7.5)]
    best = build_insights(*_stats(*different))[-1]
    assert best.startswith("直近7日間で最も調子が良かった日は11/13（金）")
    assert best.endswith("睡眠7.5時間")


def test_no_records_have_no_insights() -> None:
    assert build_insights(*_stats()) == []


# ========== 体調天気 ==========
@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        (GOOD, GOOD, Weather(first="晴れ", second="晴れ")),
        (NORMAL, NORMAL, Weather(first="曇り", second="曇り")),
        (BAD, GOOD, Weather(first="雨", second="晴れ")),
    ],
)
def test_weather_is_decided_by_first_and_second_half(
    first: dict[str, int], second: dict[str, int], expected: Weather
) -> None:
    current, _ = _stats(_ago(3, **first), _ago(2, **first), _ago(1, **second), _ago(0, **second))

    assert build_weather(current) == expected


def test_weather_needs_three_days() -> None:
    assert build_weather(_stats(_ago(0), _ago(1))[0]) is None
