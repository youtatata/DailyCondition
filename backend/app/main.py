"""FastAPI アプリケーションのエントリーポイント。"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.keepalive import router as keepalive_router
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers

ALLOWED_METHODS = ["GET", "POST", "PUT", "DELETE"]
ALLOWED_HEADERS = ["Authorization", "Content-Type"]

_settings = get_settings()
_docs_enabled = _settings.enable_api_docs

app = FastAPI(
    title="Daily Condition API",
    version="1.0.0",
    # 本番では API の一覧を公開しない
    docs_url="/docs" if _docs_enabled else None,
    redoc_url="/redoc" if _docs_enabled else None,
    openapi_url="/openapi.json" if _docs_enabled else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origin_list,
    allow_methods=ALLOWED_METHODS,
    allow_headers=ALLOWED_HEADERS,
)
register_error_handlers(app)
app.include_router(api_router)
app.include_router(keepalive_router)


@app.get("/health")
def health() -> dict[str, str]:
    """稼働確認。スリープ復帰の確認にも使うため DB には接続しない。"""
    return {"status": "ok"}
