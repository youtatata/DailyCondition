"""記録 API のテスト。開発用 DB に接続する。

- テスト用ユーザー（test1@example.com / test2@example.com）を Supabase に登録しておく必要がある
- 各テストはトランザクション内で実行し、最後に取り消すため、DB にデータは残らない
- DB に接続できない、またはテスト用ユーザーがいない場合はスキップする
"""

from collections.abc import Callable, Iterator
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api.v1.records import DAILY_RECORD_LIMIT
from app.core.db import get_db, get_engine
from app.main import app

TEST_USER_EMAILS = ("test1@example.com", "test2@example.com")
# 実際の記録と重ならないよう、テストでは2001年の日付を使う
DAY = "2001-01-01"
NEXT_DAY = "2001-01-02"
MONTH = "2001-01"


@pytest.fixture(scope="module")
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


class ApiUser:
    """指定したユーザーとして API を呼ぶ。"""

    def __init__(self, client: TestClient, token: str) -> None:
        self._client = client
        self._headers = {"Authorization": f"Bearer {token}"}

    def get(self, path: str, **params: str) -> httpx.Response:
        return self._client.get(path, params=params, headers=self._headers)

    def post(self, path: str, body: dict[str, Any]) -> httpx.Response:
        return self._client.post(path, json=body, headers=self._headers)

    def put(self, path: str, body: dict[str, Any]) -> httpx.Response:
        return self._client.put(path, json=body, headers=self._headers)

    def delete(self, path: str) -> httpx.Response:
        return self._client.delete(path, headers=self._headers)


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


def _payload(recorded_at: str = f"{DAY}T08:30:00+09:00", **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "recorded_at": recorded_at,
        "overall": 2,
        "fatigue": 4,
        "mood": 3,
        "sleep_hours": 6.5,
        "sleep_quality": 2,
        "note": "朝から少しだるい",
        "symptoms": [
            {"symptom_id": 99, "severity": 2, "duration": None, "note": "目の疲れ"},
            {"symptom_id": 2, "severity": 1, "duration": "half_day", "note": None},
        ],
    }
    payload.update(overrides)
    return payload


def _create(user: ApiUser, **kwargs: Any) -> dict[str, Any]:
    response = user.post("/api/v1/records", _payload(**kwargs))
    assert response.status_code == 201, response.text
    return response.json()


# ========== 作成・取得 ==========
def test_create_and_get_record(alice: ApiUser) -> None:
    created = _create(alice)

    assert created["recorded_at"] == f"{DAY}T08:30:00+09:00"
    assert created["record_date"] == DAY
    assert created["overall"] == 2
    assert created["sleep_hours"] == 6.5
    assert created["note"] == "朝から少しだるい"
    # 症状は symptom_id の昇順で返る
    assert created["symptoms"] == [
        {"symptom_id": 2, "severity": 1, "duration": "half_day", "note": None},
        {"symptom_id": 99, "severity": 2, "duration": None, "note": "目の疲れ"},
    ]
    assert created["created_at"].endswith("+09:00")

    response = alice.get(f"/api/v1/records/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_record_date_is_decided_in_japan_time(alice: ApiUser) -> None:
    """UTC では前日でも、日本時間で翌日なら翌日の記録になる。"""
    created = _create(alice, recorded_at="2000-12-31T15:30:00+00:00")

    assert created["record_date"] == DAY
    assert created["recorded_at"] == f"{DAY}T00:30:00+09:00"


def test_list_records_by_date_and_month(alice: ApiUser) -> None:
    evening = _create(alice, recorded_at=f"{DAY}T20:00:00+09:00")
    morning = _create(alice, recorded_at=f"{DAY}T07:00:00+09:00")
    next_day = _create(alice, recorded_at=f"{NEXT_DAY}T07:00:00+09:00")

    by_date = alice.get("/api/v1/records", date=DAY).json()["items"]
    by_month = alice.get("/api/v1/records", month=MONTH).json()["items"]

    # 記録日時の昇順
    assert [r["id"] for r in by_date] == [morning["id"], evening["id"]]
    assert [r["id"] for r in by_month] == [morning["id"], evening["id"], next_day["id"]]


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({}, id="none"),
        pytest.param({"date": DAY, "month": MONTH}, id="both"),
        pytest.param({"month": "2001-13"}, id="invalid-month"),
        pytest.param({"month": "2001-1"}, id="invalid-month-format"),
        pytest.param({"date": "2001-02-30"}, id="invalid-date"),
    ],
)
def test_list_records_requires_one_valid_period(alice: ApiUser, params: dict[str, str]) -> None:
    response = alice.get("/api/v1/records", **params)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_unknown_symptom_and_missing_required_note_are_rejected(alice: ApiUser) -> None:
    symptoms = [
        {"symptom_id": 50, "severity": 1},
        {"symptom_id": 99, "severity": 1, "note": "  "},
    ]

    response = alice.post("/api/v1/records", _payload(symptoms=symptoms))

    assert response.status_code == 422
    assert [d["field"] for d in response.json()["error"]["details"]] == [
        "symptoms.0.symptom_id",
        "symptoms.1.note",
    ]


# ========== 更新・削除 ==========
def test_update_replaces_all_fields_and_symptoms(alice: ApiUser) -> None:
    created = _create(alice)
    new_body = _payload(
        recorded_at=f"{DAY}T21:00:00+09:00",
        overall=3,
        sleep_hours=None,
        note=None,
        symptoms=[{"symptom_id": 2, "severity": 3, "duration": "all_day"}],
    )

    response = alice.put(f"/api/v1/records/{created['id']}", new_body)

    assert response.status_code == 200
    updated = response.json()
    assert updated["recorded_at"] == f"{DAY}T21:00:00+09:00"
    assert updated["overall"] == 3
    assert updated["sleep_hours"] is None
    assert updated["note"] is None
    assert updated["symptoms"] == [
        {"symptom_id": 2, "severity": 3, "duration": "all_day", "note": None}
    ]
    assert updated["updated_at"] > created["updated_at"]
    assert alice.get(f"/api/v1/records/{created['id']}").json() == updated


def test_delete_record(alice: ApiUser) -> None:
    created = _create(alice)

    response = alice.delete(f"/api/v1/records/{created['id']}")

    assert response.status_code == 204
    assert alice.get(f"/api/v1/records/{created['id']}").status_code == 404
    assert alice.get("/api/v1/records", date=DAY).json()["items"] == []


def test_unknown_record_is_not_found(alice: ApiUser) -> None:
    path = f"/api/v1/records/{uuid4()}"

    assert alice.get(path).status_code == 404
    assert alice.put(path, _payload()).status_code == 404
    assert alice.delete(path).status_code == 404


# ========== 他ユーザーの記録 ==========
def test_other_users_record_is_not_found(alice: ApiUser, bob: ApiUser) -> None:
    created = _create(alice)
    path = f"/api/v1/records/{created['id']}"

    for response in (bob.get(path), bob.put(path, _payload(overall=1)), bob.delete(path)):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "NOT_FOUND"
    assert bob.get("/api/v1/records", date=DAY).json()["items"] == []
    # 本人の記録は変更・削除されていない
    assert alice.get(path).json() == created


# ========== 1日の件数上限 ==========
def test_daily_record_limit(alice: ApiUser, bob: ApiUser) -> None:
    records = [
        _create(alice, recorded_at=f"{DAY}T{hour:02d}:00:00+09:00")
        for hour in range(DAILY_RECORD_LIMIT)
    ]

    over_limit = alice.post("/api/v1/records", _payload())
    assert over_limit.status_code == 409
    assert over_limit.json()["error"]["code"] == "DAILY_RECORD_LIMIT"

    # 同じ日の中での更新はできる
    same_day = alice.put(
        f"/api/v1/records/{records[0]['id']}", _payload(recorded_at=f"{DAY}T23:00:00+09:00")
    )
    assert same_day.status_code == 200

    # 上限に達した日へ、別の日の記録を移すことはできない
    other_day = _create(alice, recorded_at=f"{NEXT_DAY}T07:00:00+09:00")
    moved = alice.put(f"/api/v1/records/{other_day['id']}", _payload())
    assert moved.status_code == 409

    # 上限はユーザーごと
    assert bob.post("/api/v1/records", _payload()).status_code == 201
