"""AI分析 API のテスト。開発用 DB に接続する。Gemini は偽物に置き換える。"""

from collections.abc import Callable
from datetime import timedelta
from typing import Any
from uuid import UUID

import pytest
from helpers import ApiUser
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.analysis.client import AiUnavailableError, get_analysis_generator
from app.analysis.output import AiOutput
from app.core.dates import now_jst
from app.main import app
from app.models import AiAnalysis, ConditionRecord
from app.schemas.analysis import AnalysisPayload, Suggestion

PATH = "/api/v1/analysis"
OUTPUT = AiOutput(
    headline="穏やかな曇り空の一週間",
    summary="全体として安定した傾向が見られます。",
    findings=["気分は安定しています。", "疲労度は横ばいです。", "睡眠時間は一定です。"],
    suggestions=[
        Suggestion(category=category, reason="根拠", action="行動", timing="夜")
        for category in ("睡眠", "休息", "気分転換")
    ],
)
LEGACY_RESULT = {"summary": "以前の要約", "findings": ["以前の気づき"], "suggestion": "以前の提案"}


class FakeGenerator:
    def __init__(self) -> None:
        self.calls: list[AnalysisPayload] = []
        self.error: Exception | None = None

    def __call__(self, payload: AnalysisPayload) -> AiOutput:
        self.calls.append(payload)
        if self.error:
            raise self.error
        return OUTPUT


@pytest.fixture(autouse=True)
def clean_slate(db_session: Session, user_ids: tuple[UUID, UUID]) -> None:
    """既存のデータが混ざらないよう、テスト内でだけ削除する（最後に取り消される）。"""
    db_session.execute(delete(ConditionRecord).where(ConditionRecord.user_id.in_(user_ids)))
    db_session.execute(delete(AiAnalysis).where(AiAnalysis.user_id.in_(user_ids)))


@pytest.fixture
def generator(alice: ApiUser) -> FakeGenerator:
    fake = FakeGenerator()
    app.dependency_overrides[get_analysis_generator] = lambda: fake
    return fake


def _create_records(user: ApiUser, days: int) -> None:
    today = now_jst().date()
    for days_ago in range(days):
        day = today - timedelta(days=days_ago)
        body: dict[str, Any] = {
            "recorded_at": f"{day.isoformat()}T00:00:00+09:00",
            "overall": 2,
            "fatigue": 3,
            "mood": 3,
            "note": "送信してはいけないメモ",
        }
        assert user.post("/api/v1/records", body).status_code == 201


def _error_code(response: Any) -> str:
    return response.json()["error"]["code"]


def _save_past_analysis(
    db_session: Session, user_id: UUID, days_ago: int, result: dict[str, Any]
) -> None:
    created_at = now_jst() - timedelta(days=days_ago)
    db_session.add(
        AiAnalysis(
            user_id=user_id,
            period_start=created_at.date() - timedelta(days=6),
            period_end=created_at.date(),
            result=result,
            model="test",
            created_at=created_at,
        )
    )
    db_session.flush()


def test_status_with_insufficient_data(alice: ApiUser, generator: FakeGenerator) -> None:
    _create_records(alice, 2)

    body = alice.get(PATH).json()

    assert body["can_run"] is False
    assert body["reason"] == "INSUFFICIENT_DATA"
    assert body["recorded_days"] == 2
    assert body["payload_preview"] is None


def test_status_when_runnable_shows_payload(alice: ApiUser, generator: FakeGenerator) -> None:
    _create_records(alice, 3)

    body = alice.get(PATH).json()

    assert body["can_run"] is True
    assert body["reason"] is None
    assert len(body["payload_preview"]["current_period"]["daily"]) == 3
    assert "送信してはいけないメモ" not in str(body)
    assert generator.calls == []


def test_run_saves_result_and_blocks_second_run(alice: ApiUser, generator: FakeGenerator) -> None:
    _create_records(alice, 3)

    response = alice.post(PATH, {"consent": True})

    assert response.status_code == 201
    created = response.json()
    assert created["summary"] == OUTPUT.summary
    assert created["findings"] == OUTPUT.findings
    assert created["headline"] == OUTPUT.headline
    assert created["weather"] == {"first": "曇り", "second": "曇り"}
    assert [item["category"] for item in created["suggestions"]] == ["睡眠", "休息", "気分転換"]
    assert created["created_at"].endswith("+09:00")
    status = alice.get(PATH).json()
    assert status["latest"]["id"] == created["id"]
    assert status["reason"] == "ALREADY_RUN_TODAY"
    assert status["payload_preview"] is None

    second = alice.post(PATH, {"consent": True})
    assert second.status_code == 429
    assert _error_code(second) == "ANALYSIS_LIMIT_REACHED"
    assert len(generator.calls) == 1


@pytest.mark.parametrize("body", [{"consent": False}, {"consent": "true"}, {}])
def test_consent_is_required(
    alice: ApiUser, generator: FakeGenerator, body: dict[str, Any]
) -> None:
    _create_records(alice, 3)

    response = alice.post(PATH, body)

    assert response.status_code == 422
    assert _error_code(response) == "VALIDATION_ERROR"
    assert generator.calls == []


def test_insufficient_data_does_not_call_ai(alice: ApiUser, generator: FakeGenerator) -> None:
    _create_records(alice, 2)

    response = alice.post(PATH, {"consent": True})

    assert response.status_code == 422
    assert _error_code(response) == "INSUFFICIENT_DATA"
    assert generator.calls == []


def test_ai_failure_is_not_saved_or_counted(alice: ApiUser, generator: FakeGenerator) -> None:
    _create_records(alice, 3)
    generator.error = AiUnavailableError("down")

    failed = alice.post(PATH, {"consent": True})

    assert failed.status_code == 503
    assert _error_code(failed) == "AI_UNAVAILABLE"
    assert alice.get(PATH).json()["latest"] is None
    # AI 停止中も他の機能は使える
    assert alice.get("/api/v1/stats").status_code == 200

    generator.error = None
    assert alice.post(PATH, {"consent": True}).status_code == 201


def test_concurrent_run_is_rejected_by_unique_constraint(
    alice: ApiUser, generator: FakeGenerator, db_session: Session, user_ids: tuple[UUID, UUID]
) -> None:
    """事前チェックの後に別のリクエストが先に保存した場合も 429 になる。"""
    _create_records(alice, 3)

    def save_first(_payload: AnalysisPayload) -> AiOutput:
        db_session.add(
            AiAnalysis(
                user_id=user_ids[0],
                period_start=now_jst().date(),
                period_end=now_jst().date(),
                result=OUTPUT.model_dump(),
                model="test",
            )
        )
        db_session.commit()
        return OUTPUT

    app.dependency_overrides[get_analysis_generator] = lambda: save_first

    response = alice.post(PATH, {"consent": True})

    assert response.status_code == 429
    assert _error_code(response) == "ANALYSIS_LIMIT_REACHED"


def test_results_are_separated_by_user(
    alice: ApiUser, bob: ApiUser, generator: FakeGenerator
) -> None:
    _create_records(alice, 3)
    assert alice.post(PATH, {"consent": True}).status_code == 201

    body = bob.get(PATH).json()

    assert body["latest"] is None
    assert body["recorded_days"] == 0
    assert body["reason"] == "INSUFFICIENT_DATA"


def test_previous_advice_categories_are_sent(
    alice: ApiUser, generator: FakeGenerator, db_session: Session, user_ids: tuple[UUID, UUID]
) -> None:
    _save_past_analysis(db_session, user_ids[0], 1, OUTPUT.model_dump())
    _create_records(alice, 3)

    assert alice.post(PATH, {"consent": True}).status_code == 201

    assert generator.calls[0].previous_advice_categories == ["睡眠", "休息", "気分転換"]


def test_legacy_result_is_still_shown(
    alice: ApiUser, generator: FakeGenerator, db_session: Session, user_ids: tuple[UUID, UUID]
) -> None:
    _save_past_analysis(db_session, user_ids[0], 1, LEGACY_RESULT)

    body = alice.get(PATH).json()

    assert body["latest"]["suggestion"] == "以前の提案"
    assert body["latest"]["suggestions"] == []
    assert body["latest"]["headline"] is None
