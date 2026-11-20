"""テスト用の補助クラス。"""

from typing import Any

import httpx
from fastapi.testclient import TestClient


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
