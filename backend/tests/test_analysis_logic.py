"""AI分析の送信データ・出力検証のテスト。DB にも Gemini にも接続しない。"""

import json
from datetime import date, datetime
from typing import Any

import pytest

from app.analysis.client import AiUnavailableError, generate_analysis
from app.analysis.output import InvalidAiOutputError, parse_ai_output
from app.analysis.payload import analysis_periods, build_payload
from app.core.config import get_settings
from app.core.dates import JST, to_jst_date
from app.models import ConditionRecord, RecordSymptom, Symptom

TODAY = date(2026, 11, 15)
SECRET_NOTE = "秘密のメモ"
SECRET_SYMPTOM_NOTE = "秘密の症状メモ"
SYMPTOMS = [
    Symptom(id=1, code="headache", name="頭痛", sort_order=1, requires_note=False),
    Symptom(id=99, code="other", name="その他", sort_order=99, requires_note=True),
]


def _record(day: int, symptom_id: int | None = None) -> ConditionRecord:
    recorded_at = datetime(2026, 11, day, 8, 30, tzinfo=JST)
    symptoms = []
    if symptom_id is not None:
        symptoms = [RecordSymptom(symptom_id=symptom_id, severity=1, note=SECRET_SYMPTOM_NOTE)]
    return ConditionRecord(
        recorded_at=recorded_at,
        record_date=to_jst_date(recorded_at),
        overall=2,
        fatigue=3,
        mood=4,
        sleep_hours=7.0,
        sleep_quality=3,
        note=SECRET_NOTE,
        symptoms=symptoms,
    )


def _suggestion(**overrides: Any) -> dict[str, Any]:
    value = {
        "category": "睡眠",
        "reason": "睡眠7時間以上の日は疲労度が低い傾向があります。",
        "action": "いつもより30分早く布団に入ってみましょう。",
        "timing": "平日の夜",
    }
    return {**value, **overrides}


def _output(**overrides: Any) -> str:
    value: dict[str, Any] = {
        "headline": "穏やかな曇り空の一週間",
        "summary": "全体として安定した傾向が見られます。",
        "findings": ["気分は安定しています。", "疲労度は横ばいです。", "睡眠時間は一定です。"],
        "suggestions": [_suggestion(), _suggestion(category="休息"), _suggestion(category="気分転換")],
    }
    value.update(overrides)
    return json.dumps(value, ensure_ascii=False)


def test_periods_are_current_and_previous_seven_days() -> None:
    current, previous = analysis_periods(TODAY)

    assert (current.start, current.end) == (date(2026, 11, 9), TODAY)
    assert (previous.start, previous.end) == (date(2026, 11, 2), date(2026, 11, 8))


def test_payload_contains_only_aggregates() -> None:
    records = [_record(10, 99), _record(12, 1), _record(3, 1)]

    payload, recorded_days = build_payload(records, SYMPTOMS, TODAY)
    sent = payload.model_dump_json()

    assert recorded_days == 2
    assert [day.date.day for day in payload.current_period.daily] == [10, 12]
    assert payload.current_period.symptom_counts == {"頭痛": 1, "その他": 1}
    assert payload.previous_period.symptom_counts == {"頭痛": 1}
    assert SECRET_NOTE not in sent
    assert SECRET_SYMPTOM_NOTE not in sent
    assert "user_id" not in sent
    assert "recorded_at" not in sent
    assert "08:30" not in sent


def test_valid_output_is_accepted() -> None:
    output = parse_ai_output(_output())

    assert len(output.findings) == 3
    assert len(output.suggestions) == 3


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(None, id="none"),
        pytest.param("", id="empty"),
        pytest.param("JSONではない", id="not-json"),
        pytest.param(_output(findings=["1", "2"]), id="too-few-findings"),
        pytest.param(_output(findings=["1", "2", "3", "4", "5", "6"]), id="too-many-findings"),
        pytest.param(_output(findings=["1", "2", "   "]), id="blank-finding"),
        pytest.param(_output(summary=""), id="empty-summary"),
        pytest.param(_output(summary="あ" * 301), id="long-summary"),
        pytest.param(_output(extra="x"), id="extra-field"),
        pytest.param(_output(headline=""), id="empty-headline"),
        pytest.param(_output(suggestions=[_suggestion()]), id="too-few-suggestions"),
        pytest.param(_output(suggestions=[_suggestion(action=" ")] * 3), id="blank-action"),
        pytest.param(_output(suggestions=[_suggestion(category="食事")] * 3), id="bad-category"),
    ],
)
def test_invalid_output_is_rejected(text: str | None) -> None:
    with pytest.raises(InvalidAiOutputError):
        parse_ai_output(text)


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"summary": "片頭痛の傾向があります。"}, id="disease-name"),
        pytest.param({"summary": "これは不眠症です。"}, id="assertion"),
        pytest.param({"headline": "風邪に注意の一週間"}, id="headline"),
        pytest.param(
            {"suggestions": [_suggestion(action="痛み止めの薬を飲みましょう。")] * 3}, id="medicine"
        ),
        pytest.param({"suggestions": [_suggestion(reason="治療が必要です。")] * 3}, id="treatment"),
        pytest.param({"suggestions": [_suggestion(timing="サプリの後")] * 3}, id="supplement"),
        pytest.param(
            {"findings": ["睡眠不足が原因です。", "気分は安定。", "疲労は横ばい。"]},
            id="causal-assertion",
        ),
    ],
)
def test_forbidden_expression_is_rejected(overrides: dict[str, Any]) -> None:
    with pytest.raises(InvalidAiOutputError):
        parse_ai_output(_output(**overrides))


def test_symptom_word_is_not_treated_as_forbidden() -> None:
    """「症状です」は病名の断定ではないため拒否しない。"""
    output = parse_ai_output(_output(summary="最も多かったのは頭痛の症状です。"))

    assert "症状" in output.summary


def test_missing_api_key_means_ai_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "gemini_api_key", None)
    payload, _ = build_payload([_record(10)], SYMPTOMS, TODAY)

    with pytest.raises(AiUnavailableError):
        generate_analysis(payload)
