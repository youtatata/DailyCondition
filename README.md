# Daily Condition

日々の体調を記録・蓄積し、グラフやAI分析によって自身の体調変化を把握できるWebアプリケーション。

- 企画・要件：[企画書.md](企画書.md)
- 設計：[DB設計書](docs/db-design.md) / [API設計書](docs/api-design.md)

## 技術構成

| 分類 | 技術 |
|---|---|
| フロントエンド | React / TypeScript / Vite / TanStack Query |
| バックエンド | Python 3.12 / FastAPI / SQLAlchemy |
| DB・認証 | Supabase（PostgreSQL / Auth） |
| AI | Gemini API |
| 公開 | Vercel（フロントエンド）/ Render（バックエンド） |

## ディレクトリ構成

```
DailyCondition/
├─ frontend/   React アプリ
├─ backend/    FastAPI アプリ
├─ supabase/   Supabase CLI 設定・マイグレーション
└─ docs/       設計書
```

## 開発環境の構築

### 前提

- Node.js 22 以上
- Python 3.12
- Supabase のプロジェクト（開発用）

### 1. Supabase

```bash
# プロジェクト直下で実行する
# 初回のみ：Supabase へのログインとプロジェクトの紐づけ（<project-ref> は URL の 20 文字の部分）
npx supabase@3.2.0 login
npx supabase@3.2.0 link --project-ref <project-ref>

# マイグレーションの適用（CLI v3 は既定がローカルのため --remote が必要）
npx supabase@3.2.0 db push --remote
```

Supabase ダッシュボード > Authentication > Sign In / Providers > Email で「Confirm email」を無効にする（[企画書](企画書.md) 3-1）。

### 2. バックエンド

```bash
cd backend
py -3.12 -m venv .venv                 # macOS / Linux: python3.12 -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt
cp .env.example .env                   # 値を設定する
.venv/Scripts/python -m scripts.check_db   # DB 接続・マイグレーションの確認
.venv/Scripts/uvicorn app.main:app --reload --port 8000
```

- API ドキュメント：http://localhost:8000/docs

### 3. フロントエンド

```bash
cd frontend
npm install
cp .env.example .env                   # 値を設定する
npm run dev
```

- アプリ：http://localhost:5173

## テスト・チェック

```bash
# バックエンド
cd backend && .venv/Scripts/python -m pytest

# フロントエンド（型チェック + ビルド / Lint）
cd frontend && npm run build && npm run lint
```

## 環境変数

各ディレクトリの `.env.example` を参照。`.env` は Git 管理外。
Supabase の Secret Key はバックエンドでのみ使用し、フロントエンドには設定しない。
