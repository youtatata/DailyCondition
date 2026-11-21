"""退会 API のテスト。実際のユーザーは削除しない（Supabase の管理 API は偽物に置き換える）。"""

import io
import urllib.error
from collections.abc import Callable
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.core import supabase_admin
from app.core.config import get_settings
from app.core.db import get_engine
from app.core.supabase_admin import (
    AuthUserDeletionError,
    delete_auth_user,
    get_auth_user_deleter,
)
from app.main import app

PATH = "/api/v1/me"
USER_ID = UUID("22222222-2222-2222-2222-222222222222")
DUMMY_SECRET = "dummy-secret-for-test"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_delete_me_deletes_only_token_owner(
    client: TestClient, make_token: Callable[..., str]
) -> None:
    deleted: list[UUID] = []
    app.dependency_overrides[get_auth_user_deleter] = lambda: deleted.append

    response = client.delete(PATH, headers=_auth(make_token(sub=str(USER_ID))))

    assert response.status_code == 204
    assert deleted == [USER_ID]


def test_delete_me_requires_login(client: TestClient) -> None:
    deleted: list[UUID] = []
    app.dependency_overrides[get_auth_user_deleter] = lambda: deleted.append

    response = client.delete(PATH)

    assert response.status_code == 401
    assert deleted == []


def test_delete_failure_returns_common_error(
    client: TestClient, make_token: Callable[..., str]
) -> None:
    def fail(_user_id: UUID) -> None:
        raise AuthUserDeletionError("down")

    app.dependency_overrides[get_auth_user_deleter] = lambda: fail

    response = client.delete(PATH, headers=_auth(make_token()))

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"


def test_missing_secret_key_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "supabase_secret_key", None)

    with pytest.raises(AuthUserDeletionError):
        delete_auth_user(USER_ID)


class _Response:
    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_args: Any) -> None:
        return None


def test_admin_request_targets_only_given_user(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "supabase_secret_key", DUMMY_SECRET)
    requests: list[Any] = []

    def fake_urlopen(request: Any, timeout: int) -> _Response:
        requests.append(request)
        return _Response()

    monkeypatch.setattr(supabase_admin.urllib.request, "urlopen", fake_urlopen)

    delete_auth_user(USER_ID)

    assert requests[0].get_method() == "DELETE"
    assert requests[0].full_url.endswith(f"/auth/v1/admin/users/{USER_ID}")
    assert requests[0].get_header("Apikey") == DUMMY_SECRET


@pytest.mark.parametrize(("status", "succeeds"), [(404, True), (401, False), (500, False)])
def test_admin_http_errors(monkeypatch: pytest.MonkeyPatch, status: int, succeeds: bool) -> None:
    monkeypatch.setattr(get_settings(), "supabase_secret_key", DUMMY_SECRET)

    def fake_urlopen(request: Any, timeout: int) -> None:
        raise urllib.error.HTTPError(request.full_url, status, "error", None, io.BytesIO())  # type: ignore[arg-type]

    monkeypatch.setattr(supabase_admin.urllib.request, "urlopen", fake_urlopen)

    if succeeds:
        delete_auth_user(USER_ID)
    else:
        with pytest.raises(AuthUserDeletionError):
            delete_auth_user(USER_ID)


def test_user_data_is_deleted_by_cascade() -> None:
    """退会で全データが消えるよう、ユーザーデータの外部キーが CASCADE であることを確認する。"""
    query = text(
        """
        select conrelid::regclass::text, confrelid::regclass::text
        from pg_constraint
        where contype = 'f' and confdeltype = 'c'
          and conrelid::regclass::text in
            ('condition_records', 'record_symptoms', 'ai_analyses')
        """
    )
    try:
        with get_engine().connect() as connection:
            rows = {(child, parent) for child, parent in connection.execute(query)}
    except OperationalError:
        pytest.skip("開発用 DB に接続できないため、スキップします")

    assert rows == {
        ("condition_records", "auth.users"),
        ("ai_analyses", "auth.users"),
        ("record_symptoms", "condition_records"),
    }
