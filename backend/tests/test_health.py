import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

ALLOWED_ORIGIN = "http://localhost:5173"
DISALLOWED_ORIGIN = "https://evil.example.com"


def test_health_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_configured_origin() -> None:
    response = client.get("/health", headers={"Origin": ALLOWED_ORIGIN})

    assert response.headers.get("access-control-allow-origin") == ALLOWED_ORIGIN


def test_cors_rejects_unknown_origin() -> None:
    response = client.get("/health", headers={"Origin": DISALLOWED_ORIGIN})

    assert "access-control-allow-origin" not in response.headers


def test_api_docs_are_closed_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """ENABLE_API_DOCS を設定しない環境（本番）では API の一覧を公開しない。"""
    from app.core.config import Settings

    monkeypatch.delenv("ENABLE_API_DOCS", raising=False)

    assert Settings(database_url="x", supabase_url="y", _env_file=None).enable_api_docs is False


def test_settings_repr_hides_secrets() -> None:
    """テストの失敗表示やログに、機密情報の値を出さない。"""
    from app.core.config import Settings

    fake_secrets = ["fake-database-url", "fake-gemini-key", "fake-supabase-secret"]
    settings = Settings(
        database_url=fake_secrets[0],
        supabase_url="y",
        gemini_api_key=fake_secrets[1],
        supabase_secret_key=fake_secrets[2],
        _env_file=None,
    )

    assert not any(secret in repr(settings) for secret in fake_secrets)
