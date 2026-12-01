"""AI に渡す比較結果と「体調天気」の計算。事実はここで計算し、AI には文章化だけを任せる。"""

from collections.abc import Callable, Sequence

from app.schemas.analysis import Weather, WeatherKind
from app.schemas.stats import DailyStat, StatsOut
from app.services.stats import average

# 比較する各グループに必要な日数。少ない日数での偶然の差を避ける
MIN_GROUP_DAYS = 2
MIN_WEEK_DAYS = 3
# これより小さい差は「違い」として扱わない
MIN_DIFFERENCE = 0.3

SLEEP_HOURS_BORDER = 7.0
SLEEP_QUALITY_BORDER = 4
SATURDAY = 5
WEEKDAY_NAMES = "月火水木金土日"

# 体調スコア（0〜1）から天気を決める境目
SUNNY_SCORE = 0.65
CLOUDY_SCORE = 0.4

type Metric = tuple[str, Callable[[DailyStat], float | None]]
type Group = tuple[str, Sequence[DailyStat]]

_FATIGUE: Metric = ("疲労度", lambda day: day.fatigue_avg)
_MOOD: Metric = ("気分", lambda day: day.mood_avg)
_SLEEP: Metric = ("睡眠時間", lambda day: day.sleep_hours)


def _recorded(stats: StatsOut) -> list[DailyStat]:
    return [day for day in stats.daily if day.record_count > 0]


def _compare(metrics: Sequence[Metric], first: Group, second: Group, min_days: int) -> list[str]:
    """2つのグループの平均を、項目ごとに1文で比べる。日数か差が足りない項目は出さない。"""
    texts = []
    for name, get in metrics:
        values = [
            [value for day in days if (value := get(day)) is not None]
            for _, days in (first, second)
        ]
        if min(len(group) for group in values) < min_days:
            continue
        averages = [average(group) for group in values]
        if abs(averages[0] - averages[1]) < MIN_DIFFERENCE:
            continue
        texts.append(
            f"{name}の平均は、{first[0]}（{len(values[0])}日）が{averages[0]}、"
            f"{second[0]}（{len(values[1])}日）が{averages[1]}"
        )
    return texts


def _weekly_insights(current: Sequence[DailyStat], previous: Sequence[DailyStat]) -> list[str]:
    return _compare(
        (_FATIGUE, _MOOD, _SLEEP),
        ("直近7日間", current),
        ("その前の7日間", previous),
        MIN_WEEK_DAYS,
    )


def _sleep_hours_insights(days: Sequence[DailyStat]) -> list[str]:
    entered = [day for day in days if day.sleep_hours is not None]
    border = f"睡眠{SLEEP_HOURS_BORDER:g}時間"
    return _compare(
        (_FATIGUE, _MOOD),
        (f"{border}以上の日", [day for day in entered if day.sleep_hours >= SLEEP_HOURS_BORDER]),
        (f"{border}未満の日", [day for day in entered if day.sleep_hours < SLEEP_HOURS_BORDER]),
        MIN_GROUP_DAYS,
    )


def _sleep_quality_insights(days: Sequence[DailyStat]) -> list[str]:
    entered = [day for day in days if day.sleep_quality is not None]
    border = f"睡眠の満足度{SLEEP_QUALITY_BORDER}"
    return _compare(
        (_MOOD,),
        (f"{border}以上の日", [d for d in entered if d.sleep_quality >= SLEEP_QUALITY_BORDER]),
        (f"{border}未満の日", [d for d in entered if d.sleep_quality < SLEEP_QUALITY_BORDER]),
        MIN_GROUP_DAYS,
    )


def _weekend_insights(days: Sequence[DailyStat]) -> list[str]:
    return _compare(
        (_FATIGUE, _SLEEP),
        ("平日", [day for day in days if day.date.weekday() < SATURDAY]),
        ("土日", [day for day in days if day.date.weekday() >= SATURDAY]),
        MIN_GROUP_DAYS,
    )


def _score(day: DailyStat) -> float:
    """記録のある日の体調を 0〜1 で表す。総合・疲労度（逆向き）・気分を同じ重みで平均する。"""
    parts = ((day.overall_avg - 1) / 2, (5 - day.fatigue_avg) / 4, (day.mood_avg - 1) / 4)
    return sum(parts) / len(parts)


def _best_day_insight(days: Sequence[DailyStat]) -> list[str]:
    if len(days) < MIN_WEEK_DAYS:
        return []
    best = max(days, key=_score)
    if _score(best) == min(_score(day) for day in days):
        return []  # 全日同じなら「良かった日」はない
    sleep = f"、睡眠{best.sleep_hours:g}時間" if best.sleep_hours is not None else ""
    return [
        f"直近7日間で最も調子が良かった日は{best.date.month}/{best.date.day}"
        f"（{WEEKDAY_NAMES[best.date.weekday()]}）：総合{best.overall_avg}、"
        f"疲労度{best.fatigue_avg}、気分{best.mood_avg}{sleep}"
    ]


def build_insights(current: StatsOut, previous: StatsOut) -> list[str]:
    """睡眠・曜日の比較は、日数を確保するため14日間を対象にする。"""
    current_days, previous_days = _recorded(current), _recorded(previous)
    all_days = [*previous_days, *current_days]
    return [
        *_weekly_insights(current_days, previous_days),
        *_sleep_hours_insights(all_days),
        *_sleep_quality_insights(all_days),
        *_weekend_insights(all_days),
        *_best_day_insight(current_days),
    ]


def _weather_kind(days: Sequence[DailyStat]) -> WeatherKind:
    score = sum(_score(day) for day in days) / len(days)
    if score >= SUNNY_SCORE:
        return "晴れ"
    return "曇り" if score >= CLOUDY_SCORE else "雨"


def build_weather(current: StatsOut) -> Weather | None:
    """記録のある日を前半と後半に分け、「晴れのち曇り」のように表す。"""
    days = _recorded(current)
    if len(days) < MIN_WEEK_DAYS:
        return None
    middle = len(days) // 2
    return Weather(first=_weather_kind(days[:middle]), second=_weather_kind(days[middle:]))
