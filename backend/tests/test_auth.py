"""認証（JWT 検証）のテスト。DB には接続しない。"""

import time
from collections.abc import Callable

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from app.api.v1 import symptoms as symptoms_api
from app.core.db import get_db
from app.main import app
from app.models import Symptom

PROTECTED_PATH = "/api/v1/symptoms"
EXPIRED_SECONDS_AGO = 60


@pytest.fixture(autouse=True)
def fake_symptoms(monkeypatch: pytest.MonkeyPatch) -> None:
    """DB の代わりに固定の症状マスタを返す。"""
    symptom = Symptom(id=1, code="headache", name="頭痛", sort_order=1, requires_note=False)
    monkeypatch.setattr(symptoms_api, "list_symptoms", lambda _db: [symptom])
    app.dependency_overrides[get_db] = lambda: None


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _assert_unauthorized(response) -> None:  # type: ignore[no-untyped-def]
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert response.headers["www-authenticate"] == "Bearer"


def test_valid_token_is_accepted(client: TestClient, make_token: Callable[..., str]) -> None:
    response = client.get(PROTECTED_PATH, headers=_auth(make_token()))

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {"id": 1, "code": "headache", "name": "頭痛", "sort_order": 1, "requires_note": False}
        ]
    }


def test_missing_token_is_rejected(client: TestClient) -> None:
    _assert_unauthorized(client.get(PROTECTED_PATH))


def test_malformed_token_is_rejected(client: TestClient) -> None:
    _assert_unauthorized(client.get(PROTECTED_PATH, headers=_auth("not-a-jwt")))


def test_token_signed_by_other_key_is_rejected(
    client: TestClient, make_token: Callable[..., str]
) -> None:
    other_key = ec.generate_private_key(ec.SECP256R1())
    token = make_token(signing_key=other_key)

    _assert_unauthorized(client.get(PROTECTED_PATH, headers=_auth(token)))


def test_expired_token_is_rejected(client: TestClient, make_token: Callable[..., str]) -> None:
    token = make_token(exp=int(time.time()) - EXPIRED_SECONDS_AGO)

    _assert_unauthorized(client.get(PROTECTED_PATH, headers=_auth(token)))


def test_wrong_audience_is_rejected(client: TestClient, make_token: Callable[..., str]) -> None:
    token = make_token(aud="anon")

    _assert_unauthorized(client.get(PROTECTED_PATH, headers=_auth(token)))


def test_wrong_issuer_is_rejected(client: TestClient, make_token: Callable[..., str]) -> None:
    token = make_token(iss="https://evil.example.com/auth/v1")

    _assert_unauthorized(client.get(PROTECTED_PATH, headers=_auth(token)))


def test_non_uuid_subject_is_rejected(client: TestClient, make_token: Callable[..., str]) -> None:
    token = make_token(sub="not-a-uuid")

    _assert_unauthorized(client.get(PROTECTED_PATH, headers=_auth(token)))


def test_unknown_path_returns_common_error_format(client: TestClient) -> None:
    response = client.get("/no-such-path")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "NOT_FOUND", "message": "対象のデータが見つかりません"}
    }
