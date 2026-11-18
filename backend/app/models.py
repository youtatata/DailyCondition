"""DB テーブルに対応する SQLAlchemy モデル（docs/db-design.md 3章）。

テーブル定義の正はマイグレーション（supabase/migrations）。ここでは読み書きに必要な列だけを定義する。
"""

from sqlalchemy import SmallInteger, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Symptom(Base):
    __tablename__ = "symptoms"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    code: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(SmallInteger)
    requires_note: Mapped[bool]
