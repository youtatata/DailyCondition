"""認証：Supabase Auth が発行したアクセストークン（JWT）の検証。

Supabase の公開鍵（JWKS）で署名を検証するため、JWT の秘密鍵はバックエンドに置かない。
"""

from functools import lru_cache
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient, PyJWKClientConnectionError

from app.core.config import get_settings
from app.core.errors import unauthorized

JWT_ALGORITHMS = ["ES256"]
JWT_AUDIENCE = "authenticated"
REQUIRED_CLAIMS = ["exp", "sub", "aud", "iss"]
JWKS_CACHE_SECONDS = 3600
JWKS_FETCH_TIMEOUT_SECONDS = 10

_bearer = HTTPBearer(auto_error=False)


def _auth_base_url() -> str:
    return f"{get_settings().supabase_url.rstrip('/')}/auth/v1"


@lru_cache
def get_jwks_client() -> PyJWKClient:
    """公開鍵の取得クライアント。取得した鍵は一定時間キャッシュする。"""
    return PyJWKClient(
        f"{_auth_base_url()}/.well-known/jwks.json",
        lifespan=JWKS_CACHE_SECONDS,
        timeout=JWKS_FETCH_TIMEOUT_SECONDS,
    )


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    jwks_client: PyJWKClient = Depends(get_jwks_client),
) -> UUID:
    """リクエストのトークンを検証し、ログインユーザーの ID を返す。失敗時は 401。"""
    if credentials is None:
        raise unauthorized()

    token = credentials.credentials
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=JWT_ALGORITHMS,
            audience=JWT_AUDIENCE,
            issuer=_auth_base_url(),
            options={"require": REQUIRED_CLAIMS},
        )
        return UUID(payload["sub"])
    except PyJWKClientConnectionError:
        # 公開鍵を取得できないのはサーバー側の問題のため、401 にせず 500 として扱う
        raise
    except (jwt.PyJWTError, ValueError):
        raise unauthorized() from None
