"""記録の入力チェックのテスト。DB には接続しない。"""

from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.dates import now_jst
from app.core.db import get_db
from app.main import app
from app.schemas.record import RecordInput


def _payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "recorded_at": "2026-11-15T08:30:00+09:00",
        "overall": 2,
        "fatigue": 4,
        "mood": 3,
        "sleep_hours": 6.5,
        "sleep_quality": 2,
        "note": "朝から少しだるい",
        "symptoms": [{"symptom_id": 2, "severity": 1, "duration": "half_day", "note": None}],
    }
    payload.update(overrides)
    return payload


def test_valid_input_is_accepted() -> None:
    record = RecordInput.model_validate(_payload())

    assert record.overall == 2
    assert record.symptoms[0].duration == "half_day"


def test_optional_fields_can_be_omitted() -> None:
    payload = _payload()
    for field in ("sleep_hours", "sleep_quality", "note", "symptoms"):
        del payload[field]

    record = RecordInput.model_validate(payload)

    assert record.sleep_hours is None
    assert record.symptoms == []


def test_blank_text_becomes_null_and_is_trimmed() -> None:
    record = RecordInput.model_validate(
        _payload(
            note="   ",
            symptoms=[{"symptom_id": 99, "severity": 1, "note": "  目の疲れ  "}],
        )
    )

    assert record.note is None
    assert record.symptoms[0].note == "目の疲れ"


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"overall": 0}, id="overall-too-small"),
        pytest.param({"overall": 4}, id="overall-too-large"),
        pytest.param({"fatigue": 6}, id="fatigue-too-large"),
        pytest.param({"mood": 0}, id="mood-too-small"),
        pytest.param({"sleep_hours": 6.25}, id="sleep-not-half-step"),
        pytest.param({"sleep_hours": 24.5}, id="sleep-too-long"),
        pytest.param({"sleep_hours": -0.5}, id="sleep-negative"),
        pytest.param({"sleep_quality": 6}, id="sleep-quality-too-large"),
        pytest.param({"note": "あ" * 1001}, id="note-too-long"),
        pytest.param({"recorded_at": "2026-11-15T08:30:00"}, id="no-timezone"),
        pytest.param({"recorded_at": "1999-12-31T23:59:00+09:00"}, id="before-2000"),
        pytest.param({"unknown": 1}, id="extra-field"),
        pytest.param(
            {"symptoms": [{"symptom_id": 1, "severity": 4}]}, id="severity-too-large"
        ),
        pytest.param(
            {"symptoms": [{"symptom_id": 1, "severity": 1, "duration": "week"}]},
            id="unknown-duration",
        ),
        pytest.param(
            {"symptoms": [{"symptom_id": 99, "severity": 1, "note": "あ" * 101}]},
            id="symptom-note-too-long",
        ),
        pytest.param(
            {"symptoms": [{"symptom_id": 1, "severity": 1}, {"symptom_id": 1, "severity": 2}]},
            id="duplicate-symptom",
        ),
        pytest.param(
            {"symptoms": [{"symptom_id": i, "severity": 1} for i in range(1, 8)]},
            id="too-many-symptoms",
        ),
    ],
)
def test_invalid_input_is_rejected(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        RecordInput.model_validate(_payload(**overrides))


def test_future_datetime_is_rejected() -> None:
    future = (now_jst() + timedelta(hours=1)).isoformat()

    with pytest.raises(ValidationError, match="未来の日時は指定できません"):
        RecordInput.model_validate(_payload(recorded_at=future))


def test_slightly_future_datetime_is_accepted() -> None:
    """端末の時計のずれを考慮し、数分先までは受け付ける。"""
    near_future = (now_jst() + timedelta(minutes=1)).isoformat()

    RecordInput.model_validate(_payload(recorded_at=near_future))


def test_validation_error_response_is_in_japanese(
    client: TestClient, make_token: Callable[..., str]
) -> None:
    app.dependency_overrides[get_db] = lambda: None

    response = client.post(
        "/api/v1/records",
        json=_payload(overall=4, sleep_hours=6.25),
        headers={"Authorization": f"Bearer {make_token()}"},
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "入力内容に誤りがあります",
            "details": [
                {"field": "overall", "message": "3以下の値を指定してください"},
                {"field": "sleep_hours", "message": "0.5刻みで指定してください"},
            ],
        }
    }
