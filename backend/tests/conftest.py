"""テスト共通設定。

backend/.env があれば読み込む（DB を使うテストは開発用 DB に接続する）。
.env が無くても DB を使わないテストは動くよう、必須の環境変数にダミー値を入れる
（アプリの読み込み前に設定する必要があるため、import より先に行う）。
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
os.environ.setdefault("DATABASE_URL", "postgresql://user:pass@localhost:5432/test")
os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")

import time  # noqa: E402
from collections.abc import Callable, Iterator  # noqa: E402
from dataclasses import dataclass  # noqa: E402
from typing import Any  # noqa: E402
from uuid import UUID  # noqa: E402

import jwt  # noqa: E402
import pytest  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from helpers import ApiUser  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.db import get_db, get_engine  # noqa: E402
from app.core.security import get_jwks_client  # noqa: E402
from app.main import app  # noqa: E402

TEST_USER_ID = UUID("11111111-1111-1111-1111-111111111111")
TEST_ISSUER = f"{os.environ['SUPABASE_URL'].rstrip('/')}/auth/v1"
TEST_KEY_ID = "test-key"
# DB を使うテストで使う、Supabase に登録済みのテスト用ユーザー（README「テスト・チェック」）
TEST_USER_EMAILS = ("test1@example.com", "test2@example.com")
TOKEN_LIFETIME_SECONDS = 3600


@dataclass
class _SigningKey:
    key: Any


class FakeJwksClient:
    """Supabase の公開鍵取得の代わりに、テスト用の公開鍵を返す。"""

    def __init__(self, public_key: Any) -> None:
        self._public_key = public_key

    def get_signing_key_from_jwt(self, token: str) -> _SigningKey:
        jwt.get_unverified_header(token)  # 形式が不正なトークンは本物と同様に例外にする
        return _SigningKey(self._public_key)


@pytest.fixture(scope="session")
def private_key() -> ec.EllipticCurvePrivateKey:
    return ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def make_token(private_key: ec.EllipticCurvePrivateKey) -> Callable[..., str]:
    """テスト用のアクセストークンを作る。引数で任意のクレームを上書きできる。"""

    def _make(signing_key: ec.EllipticCurvePrivateKey | None = None, **overrides: Any) -> str:
        now = int(time.time())
        payload: dict[str, Any] = {
            "sub": str(TEST_USER_ID),
            "aud": "authenticated",
            "iss": TEST_ISSUER,
            "iat": now,
            "exp": now + TOKEN_LIFETIME_SECONDS,
            "role": "authenticated",
        }
        payload.update(overrides)
        return jwt.encode(
            payload,
            signing_key or private_key,
            algorithm="ES256",
            headers={"kid": TEST_KEY_ID},
        )

    return _make


@pytest.fixture
def client(private_key: ec.EllipticCurvePrivateKey) -> Iterator[TestClient]:
    app.dependency_overrides[get_jwks_client] = lambda: FakeJwksClient(private_key.public_key())
    yield TestClient(app)
    app.dependency_overrides.clear()


# ========== DB を使うテスト ==========
# 各テストはトランザクション内で実行し、最後に取り消すため、DB にデータは残らない。
# DB に接続できない、またはテスト用ユーザーがいない場合はスキップする。

@pytest.fixture(scope="session")
def user_ids() -> tuple[UUID, UUID]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(
                text("select email, id from auth.users where email = any(:emails)"),
                {"emails": list(TEST_USER_EMAILS)},
            ).all()
    except OperationalError:
        pytest.skip("開発用 DB に接続できないため、DB を使うテストをスキップします")
    ids = {email: user_id for email, user_id in rows}
    if len(ids) != len(TEST_USER_EMAILS):
        pytest.skip(f"テスト用ユーザー {TEST_USER_EMAILS} が Supabase に登録されていません")
    return ids[TEST_USER_EMAILS[0]], ids[TEST_USER_EMAILS[1]]


@pytest.fixture
def db_session() -> Iterator[Session]:
    """テストごとにトランザクションを開始し、終了時に取り消す。"""
    with get_engine().connect() as connection:
        transaction = connection.begin()
        # API 内の commit はセーブポイントの確定になり、外側のトランザクションは取り消せる
        session = Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        app.dependency_overrides[get_db] = lambda: session
        yield session
        session.close()
        transaction.rollback()


@pytest.fixture
def alice(
    client: TestClient,
    make_token: Callable[..., str],
    user_ids: tuple[UUID, UUID],
    db_session: Session,
) -> ApiUser:
    return ApiUser(client, make_token(sub=str(user_ids[0])))


@pytest.fixture
def bob(
    client: TestClient,
    make_token: Callable[..., str],
    user_ids: tuple[UUID, UUID],
    db_session: Session,
) -> ApiUser:
    return ApiUser(client, make_token(sub=str(user_ids[1])))
