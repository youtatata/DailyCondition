"""FastAPI アプリケーションのエントリーポイント。"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings

ALLOWED_METHODS = ["GET", "POST", "PUT", "DELETE"]
ALLOWED_HEADERS = ["Authorization", "Content-Type"]

app = FastAPI(title="Daily Condition API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=ALLOWED_METHODS,
    allow_headers=ALLOWED_HEADERS,
)


@app.get("/health")
def health() -> dict[str, str]:
    """稼働確認。スリープ復帰の確認にも使うため DB には接続しない。"""
    return {"status": "ok"}
