# Daily Condition

日々の体調を記録・蓄積し、グラフやAI分析によって自身の体調変化を把握できるWebアプリケーション。
スマートフォンでの利用を中心に、1回の記録を30秒程度で終えられることを目指した。

気分の落ち込みや体調不良がある人も使うことを想定し、**あおらない・責めない**表現と仕組みにしている。
医療診断を目的とせず、日常の振り返りを支援する。

- 企画・要件：[企画書.md](企画書.md)
- 設計：[DB設計書](docs/db-design.md) / [API設計書](docs/api-design.md)

## 画面

スクリーンショットは架空のデータで作成している。

| 記録 | グラフ | AI分析 | AIへの送信内容の確認 |
|---|---|---|---|
| <img src="docs/images/record.png" width="200" alt="体調を記録する画面"> | <img src="docs/images/stats.png" width="200" alt="体調の一覧と体調推移のグラフ"> | <img src="docs/images/analysis.png" width="200" alt="AI分析の結果"> | <img src="docs/images/consent.png" width="200" alt="AIへ送信する内容の確認画面"> |

## 主な機能

| 機能 | 内容 |
|---|---|
| 体調の記録 | 総合的な体調（3段階）・疲労度・気分（5段階）、睡眠時間・睡眠の満足度、症状（程度・継続時間）、メモ。同じ日に複数回記録できる |
| 履歴 | 月単位で日ごとに表示。日付を指定して移動でき、記録の編集・削除ができる |
| グラフ | 直近7日・30日の体調の一覧（色のマス目）、項目別の体調推移、睡眠と体調、症状の発生頻度 |
| AI分析 | 直近7日間の振り返り（要約・気づき）、具体的な提案3つ（根拠・やること・いつ）、1週間の体調を天気で表す「体調天気」 |
| その他 | ホーム画面への追加（PWA）、退会（全データの削除）、利用上の注意・プライバシーの説明 |

## 工夫した点

### 使う人の状態に合わせた表現

- AIの文章は、ユーモア・応援・「目標」「達成」などの言葉を使わず、落ち着いた調子にする。提案は「〜してみるのもよさそうです」のように、しなくてもよいことが伝わる書き方にする
- つらい週は悪い数値を並べず、休むことを優先した提案にする
- 目標日数を競う機能は、負担になり得るため採用しなかった
- グラフでは、疲労度だけ「数値が大きいほどつらい」ため、色のマス目では向きをほかの項目にそろえている

### AIの使い方

- **平均・回数・比較などの事実は Python で計算し、AIには文章化だけを任せる。** AIが数値を誤って計算することを防ぐ
- AIの出力は JSON 形式で受け取り、形式・項目数・禁止表現（病名、薬、診断、因果の断定など）を検査する。問題があれば表示しない
- AI分析は1日1回までとし、DB の一意制約で同時実行も防ぐ。AIが使えないときも、記録・履歴・グラフは通常どおり使える

### プライバシー

- AIへは日別の集計値と症状の回数だけを送り、メモ・メールアドレス・ユーザーIDは送らない
- 実行のたびに送信内容をそのまま画面に表示し、同意を得てから送信する
- すべての API で本人のデータだけに絞り込み、DB では RLS（行単位のアクセス制御）も有効にしている。他人の記録へのアクセスには、存在を知らせないよう 404 を返す

### 無料枠での運用

- Vercel・Render・Supabase・Gemini API の無料枠だけで運用している
- Supabase は一定期間アクセスがないと休止するため、GitHub Actions で定期的に API を呼んで防いでいる
- Render のサーバー起動待ちの間は「サーバーを起動しています」と表示し、自動で再試行する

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
- Supabase のプロジェクト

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

- API ドキュメント：http://localhost:8000/docs（`.env` に `ENABLE_API_DOCS=true` を設定したときのみ。本番では公開しない）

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

- 記録・集計・AI分析の API テストは Supabase の DB に接続する（Gemini と Supabase の管理 API は偽物に置き換える）。事前に Supabase へテスト用ユーザー `test1@example.com` / `test2@example.com` を登録しておく（アプリの新規登録画面から登録できる）
- 各テストはトランザクション内で実行して最後に取り消すため、DB にデータは残らない
- DB に接続できない、またはテスト用ユーザーがいない場合、これらのテストはスキップされる

## バックエンドのライブラリの追加・更新

本番と開発環境でライブラリの版をそろえるため、間接的に使われるものも含めて `requirements.txt` で版を固定している。

| ファイル | 内容 |
|---|---|
| `backend/requirements.in` | 直接使うライブラリ。追加・更新するときはここを編集する |
| `backend/requirements.txt` | 自動生成（手で編集しない）。全ライブラリの版を固定した一覧。Render はこのファイルでインストールする |

```bash
cd backend
# requirements.in を編集してから、一覧を作り直す（Windows・Linux の両方に対応した一覧になる）
.venv/Scripts/uv pip compile requirements.in --universal --python-version 3.12 -o requirements.txt
.venv/Scripts/pip install -r requirements-dev.txt   # 開発環境にも反映する
```

## API の型の生成

フロントエンドの API の型（`frontend/src/lib/apiSchema.ts`）は、バックエンドの API 仕様から自動生成する。
API の入出力を変更したら、次の手順で生成し直す。

```bash
cd backend && .venv/Scripts/python -m scripts.export_openapi   # frontend/openapi.json を更新
cd ../frontend && npm run gen:api                              # apiSchema.ts を更新
```

## 環境変数

各ディレクトリの `.env.example` を参照。`.env` は Git 管理外。
Supabase の Secret Key はバックエンドでのみ使用し、フロントエンドには設定しない。

## デプロイ

どちらも GitHub の `main` ブランチへのプッシュで自動デプロイされる。

### バックエンド（Render / Web Service）

| 項目 | 値 |
|---|---|
| Root Directory | `backend` |
| Runtime | Python 3（バージョンは `backend/.python-version` で指定） |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` |

環境変数：`DATABASE_URL` / `SUPABASE_URL` / `CORS_ORIGINS`（Vercel の URL。末尾のスラッシュなし） / `GEMINI_API_KEY`（未設定の場合、AI分析のみ利用不可） / `SUPABASE_SECRET_KEY`（未設定の場合、退会のみ失敗する） / `KEEPALIVE_TOKEN`（下記「Supabase の休止対策」で使用）

`ENABLE_API_DOCS` は本番では設定しない。

### フロントエンド（Vercel）

| 項目 | 値 |
|---|---|
| Root Directory | `frontend` |
| Framework Preset | Vite |

環境変数：`VITE_API_BASE_URL`（Render の URL）/ `VITE_SUPABASE_URL` / `VITE_SUPABASE_PUBLISHABLE_KEY`

- `VITE_` で始まる環境変数はビルド時に埋め込まれるため、変更後は再デプロイが必要
- `frontend/vercel.json` で全パスを `index.html` に向け、画面の再読み込みで 404 にならないようにしている

### Supabase

Authentication > URL Configuration の Site URL に Vercel の URL を設定する。

### DB の運用

限定公開の間は Supabase を1プロジェクトで運用しており、マイグレーションは利用者のデータに直接適用される。

- 動作確認はテスト用アカウントと架空のデータだけで行う
- テスト用アカウントには長いランダムなパスワードを設定する
- **DB の構造を変更する前に、必ずバックアップを取る**（出力先は Git 管理外の `docs/archive/`）

```bash
# プロジェクト直下で実行する
npx supabase@3.2.0 db dump --remote -f docs/archive/backup_schema.sql
npx supabase@3.2.0 db dump --remote --data-only -f docs/archive/backup_data.sql
npx supabase@3.2.0 db push --remote
```

### Supabase の休止対策

GitHub Actions（`.github/workflows/keepalive.yml`）が月・木の朝に本番 API を呼び、DB の症状マスタを1件読む。利用者のデータは読まない。

| 設定場所 | 名前 | 値 |
|---|---|---|
| Render の Environment | `KEEPALIVE_TOKEN` | ランダムな合言葉 |
| GitHub > Settings > Secrets and variables > Actions > Secrets | `KEEPALIVE_TOKEN` | Render と同じ値 |
| 同じ画面の Variables | `API_BASE_URL` | Render の URL（末尾のスラッシュなし） |

- 動作確認は GitHub の Actions タブで `Supabase keepalive` を選び、Run workflow から手動実行する
- リポジトリを Public にすると、60 日間更新がない場合に定期実行が自動で無効になる

### 注意

- Render は一定時間アクセスがないと停止し、次のアクセス時の起動に数十秒かかる
- Supabase は 7 日間アクセスがないとプロジェクトが一時停止する（上記の定期実行で防ぐ）
