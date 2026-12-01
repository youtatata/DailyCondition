"""グラフ用の集計（企画書 7-3、docs/db-design.md 5章）。

DB から取得した記録をメモリ上で集計する（1人あたり最大 30日×10件 のため十分に軽い）。
DB に依存しないため、集計ルールを単体でテストできる。AI分析（工程10）でも同じ集計を使う。
"""

from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.models import ConditionRecord, Symptom
from app.schemas.stats import DailyStat, Period, StatsOut, SymptomCount

# 平均値は小数第1位で四捨五入する（Python の round は偶数への丸めのため使わない）
AVERAGE_PRECISION = Decimal("0.1")


def period_ending(today: date, days: int) -> Period:
    """今日を含む直近 days 日間（例：7日なら 今日−6日 〜 今日）。"""
    return Period(start=today - timedelta(days=days - 1), end=today)


def average(values: Sequence[float]) -> float | None:
    if not values:
        return None
    # float の誤差で四捨五入がずれないよう、文字列を経由して Decimal にする
    mean = sum(Decimal(str(value)) for value in values) / Decimal(len(values))
    return float(mean.quantize(AVERAGE_PRECISION, rounding=ROUND_HALF_UP))


def _first_entered[T](
    records: Sequence[ConditionRecord], get: Callable[[ConditionRecord], T | None]
) -> T | None:
    """記録日時が最も早い記録から順に見て、最初に入力されている値（その日の睡眠の判定）。"""
    for record in records:
        value = get(record)
        if value is not None:
            return value
    return None


def _daily_stat(day: date, records: Sequence[ConditionRecord]) -> DailyStat:
    ordered = sorted(records, key=lambda record: record.recorded_at)
    return DailyStat(
        date=day,
        record_count=len(ordered),
        overall_avg=average([record.overall for record in ordered]),
        fatigue_avg=average([record.fatigue for record in ordered]),
        mood_avg=average([record.mood for record in ordered]),
        sleep_hours=_first_entered(ordered, lambda record: record.sleep_hours),
        sleep_quality=_first_entered(ordered, lambda record: record.sleep_quality),
    )


def _symptom_counts(
    records: Sequence[ConditionRecord], symptoms: Sequence[Symptom]
) -> list[SymptomCount]:
    """症状が記録された記録の件数。件数の多い順、同数は症状マスタの表示順。"""
    counts = Counter(item.symptom_id for record in records for item in record.symptoms)
    ordered = sorted(
        (symptom for symptom in symptoms if counts[symptom.id] > 0),
        key=lambda symptom: (-counts[symptom.id], symptom.sort_order),
    )
    return [
        SymptomCount(symptom_id=symptom.id, name=symptom.name, count=counts[symptom.id])
        for symptom in ordered
    ]


def build_stats(
    records: Sequence[ConditionRecord], symptoms: Sequence[Symptom], period: Period
) -> StatsOut:
    """期間内の記録を集計する。daily には期間内の全日付を日付の昇順で入れる。"""
    by_date: defaultdict[date, list[ConditionRecord]] = defaultdict(list)
    for record in records:
        if period.start <= record.record_date <= period.end:
            by_date[record.record_date].append(record)

    day_count = (period.end - period.start).days + 1
    days = [period.start + timedelta(days=offset) for offset in range(day_count)]
    in_period = [record for day_records in by_date.values() for record in day_records]
    return StatsOut(
        period=period,
        recorded_days=len(by_date),
        daily=[_daily_stat(day, by_date.get(day, [])) for day in days],
        symptoms=_symptom_counts(in_period, symptoms),
    )
