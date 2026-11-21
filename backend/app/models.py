"""DB テーブルに対応する SQLAlchemy モデル（docs/db-design.md 3章）。

テーブル定義の正はマイグレーション（supabase/migrations）。ここでは読み書きに必要な列だけを定義する。
"""

from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Computed, Date, DateTime, ForeignKey, Numeric, SmallInteger, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Symptom(Base):
    __tablename__ = "symptoms"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    code: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(SmallInteger)
    requires_note: Mapped[bool]


class ConditionRecord(Base):
    __tablename__ = "condition_records"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[UUID]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # DB の生成列（日本時間の日付）。アプリからは書き込まない
    record_date: Mapped[date] = mapped_column(
        Date, Computed("((recorded_at at time zone 'Asia/Tokyo')::date)", persisted=True)
    )
    overall: Mapped[int] = mapped_column(SmallInteger)
    fatigue: Mapped[int] = mapped_column(SmallInteger)
    mood: Mapped[int] = mapped_column(SmallInteger)
    sleep_hours: Mapped[float | None] = mapped_column(Numeric(3, 1, asdecimal=False))
    sleep_quality: Mapped[int | None] = mapped_column(SmallInteger)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # 削除時は DB の ON DELETE CASCADE に任せる（passive_deletes）
    symptoms: Mapped[list["RecordSymptom"]] = relationship(
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="RecordSymptom.symptom_id",
        lazy="selectin",
    )


class RecordSymptom(Base):
    __tablename__ = "record_symptoms"

    record_id: Mapped[UUID] = mapped_column(
        ForeignKey("condition_records.id", ondelete="CASCADE"), primary_key=True
    )
    symptom_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    severity: Mapped[int] = mapped_column(SmallInteger)
    duration: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str | None] = mapped_column(Text)


class AiAnalysis(Base):
    __tablename__ = "ai_analyses"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[UUID]
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    result: Mapped[dict[str, Any]] = mapped_column(JSONB)
    model: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # DB の生成列（日本時間の日付）。1日1回の制限は (user_id, analysis_date) の一意制約で保証する
    analysis_date: Mapped[date] = mapped_column(
        Date, Computed("((created_at at time zone 'Asia/Tokyo')::date)", persisted=True)
    )
