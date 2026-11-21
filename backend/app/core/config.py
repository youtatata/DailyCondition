"""環境変数から設定を読み込む。"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Supabase が発行する接続文字列の形式と、SQLAlchemy + psycopg 3 が要求する形式
_POSTGRES_SCHEME = "postgresql://"
_SQLALCHEMY_SCHEME = "postgresql+psycopg://"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # 機密情報は repr=False にして、ログやテストの失敗表示に値を出さない
    database_url: str = Field(repr=False)
    supabase_url: str
    cors_origins: str = "http://localhost:5173"
    # 未設定でもアプリは起動する（AI分析だけが「利用できません」になる）
    gemini_api_key: str | None = Field(default=None, repr=False)
    # 退会処理でのみ使う。未設定でもアプリは起動する（退会だけが失敗する）
    supabase_secret_key: str | None = Field(default=None, repr=False)
    # 定期実行の API でのみ使う。未設定の場合、その API は 404 を返す
    keepalive_token: str | None = Field(default=None, repr=False)
    # API ドキュメント（/docs）は、開発環境で明示したときだけ公開する
    enable_api_docs: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url.startswith(_POSTGRES_SCHEME):
            return _SQLALCHEMY_SCHEME + self.database_url.removeprefix(_POSTGRES_SCHEME)
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # 値は環境変数から読み込む
