"""集計ロジック（app/services/stats.py）のテスト。DB には接続しない。"""

from datetime import date, datetime
from typing import Any

import pytest

from app.core.dates import JST, to_jst_date
from app.models import ConditionRecord, RecordSymptom, Symptom
from app.schemas.stats import Period
from app.services.stats import build_stats, period_ending

SYMPTOMS = [
    Symptom(id=1, code="headache", name="頭痛", sort_order=1, requires_note=False),
    Symptom(id=2, code="nasal", name="鼻の不調", sort_order=2, requires_note=False),
    Symptom(id=99, code="other", name="その他", sort_order=99, requires_note=True),
]
PERIOD = Period(start=date(2026, 11, 9), end=date(2026, 11, 15))


def _record(recorded_at: datetime, symptom_ids: tuple[int, ...] = (), **values: Any) -> ConditionRecord:
    """テスト用の記録。record_date は DB の生成列と同じく日本時間の日付にする。"""
    fields: dict[str, Any] = {
        "overall": 2,
        "fatigue": 3,
        "mood": 3,
        "sleep_hours": None,
        "sleep_quality": None,
    }
    fields.update(values)
    return ConditionRecord(
        recorded_at=recorded_at,
        record_date=to_jst_date(recorded_at),
        symptoms=[RecordSymptom(symptom_id=symptom_id, severity=1) for symptom_id in symptom_ids],
        **fields,
    )


def _at(day: int, hour: int) -> datetime:
    return datetime(2026, 11, day, hour, 0, tzinfo=JST)


def _daily(stats: Any, day: int) -> Any:
    return next(item for item in stats.daily if item.date == date(2026, 11, day))


def test_period_includes_today() -> None:
    assert period_ending(date(2026, 11, 15), 7) == PERIOD
    assert period_ending(date(2026, 11, 30), 30) == Period(
        start=date(2026, 11, 1), end=date(2026, 11, 30)
    )


def test_daily_contains_every_date_in_order() -> None:
    stats = build_stats([_record(_at(10, 8))], SYMPTOMS, PERIOD)

    assert [item.date for item in stats.daily] == [date(2026, 11, d) for d in range(9, 16)]
    empty = _daily(stats, 9)
    assert empty.record_count == 0
    assert empty.overall_avg is None
    assert empty.sleep_hours is None


def test_daily_values_are_averages() -> None:
    records = [
        _record(_at(10, 8), overall=1, fatigue=4, mood=2),
        _record(_at(10, 20), overall=3, fatigue=5, mood=3),
    ]

    day = _daily(build_stats(records, SYMPTOMS, PERIOD), 10)

    assert day.record_count == 2
    assert day.overall_avg == 2.0
    assert day.fatigue_avg == 4.5
    assert day.mood_avg == 2.5


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        pytest.param([2, 2, 3], 2.3, id="2.333-rounds-down"),
        pytest.param([2, 3, 3], 2.7, id="2.666-rounds-up"),
        # 2.25 は偶数への丸め（Python の round）では 2.2 になるが、四捨五入では 2.3
        pytest.param([2, 2, 2, 3], 2.3, id="2.25-rounds-half-up"),
        pytest.param([1, 1, 1, 2], 1.3, id="1.25-rounds-half-up"),
    ],
)
def test_averages_round_half_up(values: list[int], expected: float) -> None:
    records = [_record(_at(10, hour), mood=value) for hour, value in enumerate(values)]

    assert _daily(build_stats(records, SYMPTOMS, PERIOD), 10).mood_avg == expected


def test_sleep_is_first_entered_value_of_the_day() -> None:
    """その日の睡眠は、睡眠が入力された最も早い記録の値（入力順ではなく記録日時順）。"""
    records = [
        _record(_at(10, 21), sleep_hours=5.0, sleep_quality=1),
        _record(_at(10, 12), sleep_hours=7.5, sleep_quality=None),
        _record(_at(10, 7)),  # 最も早いが睡眠は未入力
        _record(_at(10, 18), sleep_hours=None, sleep_quality=4),
    ]

    day = _daily(build_stats(records, SYMPTOMS, PERIOD), 10)

    assert day.sleep_hours == 7.5
    assert day.sleep_quality == 4  # 満足度も同じルールで、項目ごとに判定する


def test_records_are_grouped_by_japan_date() -> None:
    """日本時間 0:30 の記録は、UTC では前日でも当日に集計される。"""
    early_morning = datetime(2026, 11, 10, 0, 30, tzinfo=JST)

    stats = build_stats([_record(early_morning, overall=3)], SYMPTOMS, PERIOD)

    assert _daily(stats, 10).overall_avg == 3.0
    assert _daily(stats, 9).record_count == 0


def test_records_outside_period_are_ignored() -> None:
    records = [_record(_at(8, 12)), _record(_at(9, 0)), _record(_at(15, 23))]

    stats = build_stats(records, SYMPTOMS, PERIOD)

    assert stats.recorded_days == 2
    assert sum(item.record_count for item in stats.daily) == 2


def test_recorded_days_counts_dates_not_records() -> None:
    records = [_record(_at(10, 8)), _record(_at(10, 20)), _record(_at(12, 8))]

    assert build_stats(records, SYMPTOMS, PERIOD).recorded_days == 2


def test_symptom_counts_sorted_by_count_then_master_order() -> None:
    records = [
        _record(_at(10, 8), symptom_ids=(99, 2)),
        _record(_at(11, 8), symptom_ids=(2,)),
        _record(_at(12, 8), symptom_ids=(1,)),
        _record(_at(13, 8), symptom_ids=(99,)),
        _record(_at(8, 8), symptom_ids=(1, 1)),  # 期間外
    ]

    stats = build_stats(records, SYMPTOMS, PERIOD)

    assert [(s.name, s.count) for s in stats.symptoms] == [
        ("鼻の不調", 2),
        ("その他", 2),
        ("頭痛", 1),
    ]


def test_no_records() -> None:
    stats = build_stats([], SYMPTOMS, PERIOD)

    assert stats.recorded_days == 0
    assert len(stats.daily) == 7
    assert stats.symptoms == []
