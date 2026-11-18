"""テスト共通設定。

.env が無くてもテストが動くよう、必須の環境変数にダミー値を入れる
（アプリの読み込み前に設定する必要があるため、ここで行う）。
"""

import os

os.environ.setdefault("DATABASE_URL", "postgresql://user:pass@localhost:5432/test")
os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")
