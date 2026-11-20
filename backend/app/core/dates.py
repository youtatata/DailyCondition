"""日付・時刻の扱い（企画書 7-2：「日」の判定は日本時間）。"""

from datetime import date, datetime, timedelta, timezone

# 日本はサマータイムがないため固定の +09:00 で扱う（Windows でもタイムゾーンDBが不要）
JST = timezone(timedelta(hours=9), "Asia/Tokyo")


def to_jst_date(value: datetime) -> date:
    """日時を日本時間の日付に変換する（DB の生成列 record_date と同じ判定）。"""
    return value.astimezone(JST).date()


def now_jst() -> datetime:
    return datetime.now(JST)
