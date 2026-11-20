"""集計 API のテスト。開発用 DB に接続する（alice / bob フィクスチャは conftest.py）。"""

from datetime import timedelta
from typing import Any
from uuid import UUID

import pytest
from helpers import ApiUser
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.dates import now_jst
from app.models import ConditionRecord

DAYS_AGO_OUTSIDE_7 = 10


@pytest.fixture(autouse=True)
def clean_slate(db_session: Session, user_ids: tuple[UUID, UUID]) -> None:
    """手動確認で作った記録が集計に混ざらないよう、テスト内でだけ削除する（最後に取り消される）。"""
    db_session.execute(delete(ConditionRecord).where(ConditionRecord.user_id.in_(user_ids)))


def _payload(days_ago: int, **values: Any) -> dict[str, Any]:
    # 日付の境目をまたがないよう、日本時間の 0:00 ちょうどの記録にする
    day = now_jst().date() - timedelta(days=days_ago)
    payload: dict[str, Any] = {
        "recorded_at": f"{day.isoformat()}T00:00:00+09:00",
        "overall": 2,
        "fatigue": 3,
        "mood": 3,
        "symptoms": [{"symptom_id": 1, "severity": 1}],
    }
    payload.update(values)
    return payload


def _create(user: ApiUser, days_ago: int, **values: Any) -> None:
    response = user.post("/api/v1/records", _payload(days_ago, **values))
    assert response.status_code == 201, response.text


def test_stats_for_last_7_days(alice: ApiUser) -> None:
    _create(alice, 0, overall=3, sleep_hours=7.0)
    _create(alice, 6, overall=1)
    _create(alice, DAYS_AGO_OUTSIDE_7, overall=1)

    response = alice.get("/api/v1/stats")

    assert response.status_code == 200
    body = response.json()
    today = now_jst().date()
    assert body["period"] == {
        "start": (today - timedelta(days=6)).isoformat(),
        "end": today.isoformat(),
    }
    assert body["recorded_days"] == 2
    assert len(body["daily"]) == 7
    assert body["daily"][-1]["overall_avg"] == 3.0
    assert body["daily"][-1]["sleep_hours"] == 7.0
    assert body["daily"][0]["overall_avg"] == 1.0
    assert body["symptoms"] == [{"symptom_id": 1, "name": "頭痛", "count": 2}]


def test_stats_for_last_30_days(alice: ApiUser) -> None:
    _create(alice, 0)
    _create(alice, DAYS_AGO_OUTSIDE_7)

    body = alice.get("/api/v1/stats", days="30").json()

    assert len(body["daily"]) == 30
    assert body["recorded_days"] == 2


def test_stats_only_include_own_records(alice: ApiUser, bob: ApiUser) -> None:
    _create(alice, 0)

    body = bob.get("/api/v1/stats").json()

    assert body["recorded_days"] == 0
    assert body["symptoms"] == []


@pytest.mark.parametrize("days", ["1", "14", "abc"])
def test_invalid_days_is_rejected(alice: ApiUser, days: str) -> None:
    response = alice.get("/api/v1/stats", days=days)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
