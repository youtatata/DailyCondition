"""DB 接続（SQLAlchemy エンジン・セッション）。"""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

# Supabase の Session pooler は同時接続数に上限があるため、接続数を小さく保つ
POOL_SIZE = 5
MAX_OVERFLOW = 0


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().sqlalchemy_database_url,
        pool_size=POOL_SIZE,
        max_overflow=MAX_OVERFLOW,
        pool_pre_ping=True,  # スリープ復帰後などに切れた接続を自動で張り直す
    )


@lru_cache
def _get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """リクエストごとに DB セッションを渡す（FastAPI の依存性注入で使う）。"""
    with _get_session_factory()() as session:
        yield session
