"""定期実行 API のテスト。DB は偽物に差し替え、実際には接続しない。"""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.main import app

KEEPALIVE_PATH = "/internal/keepalive"
TOKEN_HEADER = "X-Keepalive-Token"
VALID_TOKEN = "test-keepalive-token"


class FakeResult:
    def first(self) -> None:
        return None


class FakeSession:
    def __init__(self) -> None:
        self.execute_count = 0

    def execute(self, _statement: Any) -> FakeResult:
        self.execute_count += 1
        return FakeResult()


@pytest.fixture
def fake_db() -> Iterator[FakeSession]:
    session = FakeSession()
    app.dependency_overrides[get_db] = lambda: session
    yield session
    app.dependency_overrides.clear()


def use_token(token: str | None) -> None:
    settings = Settings(
        database_url="x", supabase_url="y", keepalive_token=token, _env_file=None
    )
    app.dependency_overrides[get_settings] = lambda: settings


def test_keepalive_reads_db_with_valid_token(fake_db: FakeSession) -> None:
    use_token(VALID_TOKEN)

    response = TestClient(app).post(KEEPALIVE_PATH, headers={TOKEN_HEADER: VALID_TOKEN})

    assert response.status_code == 204
    assert fake_db.execute_count == 1


@pytest.mark.parametrize("headers", [{}, {TOKEN_HEADER: "wrong-token"}])
def test_keepalive_rejects_missing_or_wrong_token(
    fake_db: FakeSession, headers: dict[str, str]
) -> None:
    use_token(VALID_TOKEN)

    response = TestClient(app).post(KEEPALIVE_PATH, headers=headers)

    assert response.status_code == 401
    assert fake_db.execute_count == 0


@pytest.mark.parametrize("configured", [None, ""])
def test_keepalive_is_closed_when_token_is_not_configured(
    fake_db: FakeSession, configured: str | None
) -> None:
    use_token(configured)

    response = TestClient(app).post(KEEPALIVE_PATH, headers={TOKEN_HEADER: ""})

    assert response.status_code == 404
    assert fake_db.execute_count == 0


def test_keepalive_is_not_in_api_schema() -> None:
    assert KEEPALIVE_PATH not in app.openapi()["paths"]
