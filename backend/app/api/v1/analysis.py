"""AI分析 API（docs/api-design.md 4-9、4-10）。"""

from datetime import date, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.analysis.client import (
    GEMINI_MODEL,
    AiUnavailableError,
    AnalysisGenerator,
    get_analysis_generator,
)
from app.analysis.output import AiOutput
from app.analysis.payload import MIN_RECORDED_DAYS, analysis_periods, build_payload
from app.core.dates import now_jst
from app.core.db import get_db
from app.core.errors import AppError
from app.core.security import get_current_user_id
from app.models import AiAnalysis
from app.repositories.analyses import get_latest_analysis
from app.repositories.records import list_records
from app.repositories.symptoms import list_symptoms
from app.schemas.analysis import (
    AnalysisOut,
    AnalysisPayload,
    AnalysisRequest,
    AnalysisStatusOut,
)

router = APIRouter(prefix="/analysis", tags=["analysis"])


def _limit_reached() -> AppError:
    return AppError(
        429, "ANALYSIS_LIMIT_REACHED", "今日のAI分析は実行済みです。明日また実行できます"
    )


def _to_out(analysis: AiAnalysis) -> AnalysisOut:
    return AnalysisOut(
        id=analysis.id,
        period_start=analysis.period_start,
        period_end=analysis.period_end,
        headline=analysis.result.get("headline"),
        weather=analysis.result.get("weather"),
        summary=analysis.result["summary"],
        findings=analysis.result["findings"],
        suggestions=analysis.result.get("suggestions", []),
        suggestion=analysis.result.get("suggestion"),
        created_at=analysis.created_at,
    )


def _load_payload(
    db: Session, user_id: UUID, today: date, latest: AiAnalysis | None
) -> tuple[AnalysisPayload, int]:
    current, previous = analysis_periods(today)
    records = list_records(db, user_id, previous.start, current.end + timedelta(days=1))
    suggestions = latest.result.get("suggestions", []) if latest else []
    return build_payload(
        records,
        list_symptoms(db),
        today,
        previous_advice_categories=[item["category"] for item in suggestions],
    )


def _build_result(output: AiOutput, payload: AnalysisPayload) -> dict[str, Any]:
    """保存する内容。体調天気は AI の出力ではなく、計算した値を使う。"""
    return {
        **output.model_dump(),
        "weather": payload.weather.model_dump() if payload.weather else None,
    }


@router.get("", response_model=AnalysisStatusOut)
def get_analysis_status(
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AnalysisStatusOut:
    """最新の結果・今日の実行可否・AI へ送信する内容を返す。"""
    today = now_jst().date()
    latest = get_latest_analysis(db, user_id)
    payload, recorded_days = _load_payload(db, user_id, today, latest)

    reason = None
    if latest is not None and latest.analysis_date == today:
        reason = "ALREADY_RUN_TODAY"
    elif recorded_days < MIN_RECORDED_DAYS:
        reason = "INSUFFICIENT_DATA"
    return AnalysisStatusOut(
        latest=_to_out(latest) if latest else None,
        can_run=reason is None,
        reason=reason,
        recorded_days=recorded_days,
        payload_preview=payload if reason is None else None,
    )


@router.post("", response_model=AnalysisOut, status_code=201)
def run_analysis(
    _body: AnalysisRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    generate: AnalysisGenerator = Depends(get_analysis_generator),
) -> AnalysisOut:
    """同意を受けて AI分析を実行し、結果を保存する。失敗時は保存せず回数にも数えない。"""
    today = now_jst().date()
    latest = get_latest_analysis(db, user_id)
    if latest is not None and latest.analysis_date == today:
        raise _limit_reached()

    payload, recorded_days = _load_payload(db, user_id, today, latest)
    if recorded_days < MIN_RECORDED_DAYS:
        raise AppError(
            422,
            "INSUFFICIENT_DATA",
            f"AI分析には直近7日間で{MIN_RECORDED_DAYS}日以上の記録が必要です",
        )

    # AI の応答を待つ間（最大30秒）は DB 接続を手放し、他の利用者の処理を妨げない
    db.rollback()
    try:
        output = generate(payload)
    except AiUnavailableError as exc:
        raise AppError(
            503, "AI_UNAVAILABLE", "現在AI分析を利用できません。時間をおいて再度お試しください"
        ) from exc

    analysis = AiAnalysis(
        user_id=user_id,
        period_start=payload.current_period.start,
        period_end=payload.current_period.end,
        result=_build_result(output, payload),
        model=GEMINI_MODEL,
    )
    db.add(analysis)
    try:
        db.commit()
    except IntegrityError as exc:
        # 同時に実行された場合、1日1回の一意制約で2件目を拒否する
        db.rollback()
        raise _limit_reached() from exc
    db.refresh(analysis)
    return _to_out(analysis)
