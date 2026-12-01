# Daily Condition API設計書

**バージョン：** 1.0（2026-11-15）
**対象：** FastAPI バックエンド
**前提：** [企画書.md](../企画書.md) v1.1、[db-design.md](db-design.md) v1.0

---

## 1. 共通仕様

| 項目 | 内容 |
|---|---|
| ベースURL | `{API_BASE_URL}/api/v1`（`/health` のみ `/api/v1` の外） |
| 形式 | JSON（UTF-8） |
| 認証 | `Authorization: Bearer <Supabaseのアクセストークン>`（`/health` 以外は必須） |
| 日時 | ISO 8601 形式、タイムゾーン付き（例：`2026-11-15T08:30:00+09:00`）。レスポンスは日本時間（+09:00）で返す |
| 日付 | `YYYY-MM-DD`（日本時間の日付） |
| 未定義の項目 | リクエストに定義外の項目がある場合は 422（Pydantic の `extra="forbid"`） |
| 文字列 | 前後の空白を除去し、空文字は `null` として扱う |
| API仕様書 | FastAPI が自動生成する OpenAPI（`/openapi.json`, `/docs`）を正とし、フロントエンドの型はここから生成する（openapi-typescript） |

### 1-1. 認証の処理

1. `Authorization` ヘッダーからトークンを取り出す
2. Supabase の公開鍵（`{SUPABASE_URL}/auth/v1/.well-known/jwks.json`、取得後はメモリにキャッシュ）で署名を検証する
3. `exp`（有効期限）、`aud = "authenticated"`、`iss = {SUPABASE_URL}/auth/v1` を検証する
4. `sub` を user_id として以降の処理に渡す
5. いずれかに失敗した場合は 401 `UNAUTHORIZED`

※FastAPI の依存性注入（`Depends(get_current_user_id)`）として実装し、全ルーターに適用する。

### 1-2. 認可

- すべてのデータ取得・更新・削除で `user_id` による絞り込みを行う
- 他ユーザーの記録・存在しない記録はどちらも 404 `NOT_FOUND` を返す（区別しない）

### 1-3. エラー形式

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "入力内容に誤りがあります",
    "details": [
      { "field": "fatigue", "message": "1〜5の値を指定してください" }
    ]
  }
}
```

- `details` は入力エラー時のみ付与する
- FastAPI 標準の入力エラー形式は、例外ハンドラーで上記形式に変換する
- `message` は画面にそのまま表示できる日本語とする
- 500 エラー時は内部情報（スタックトレース等）を返さない

### 1-4. エラーコード一覧

| HTTP | code | 発生条件 |
|---|---|---|
| 401 | UNAUTHORIZED | トークンなし・不正・期限切れ |
| 404 | NOT_FOUND | 記録が存在しない、または他ユーザーの記録 |
| 409 | DAILY_RECORD_LIMIT | 同じ日の記録が10件に達している |
| 422 | VALIDATION_ERROR | 入力値の誤り |
| 422 | INSUFFICIENT_DATA | AI分析に必要な記録日数（直近7日で3日）に満たない |
| 429 | ANALYSIS_LIMIT_REACHED | 今日はすでにAI分析を実行済み |
| 503 | AI_UNAVAILABLE | AIサービスの障害・タイムアウト（30秒）・不正な出力 |
| 500 | INTERNAL_ERROR | 想定外のエラー |

---

## 2. エンドポイント一覧

| # | メソッド | パス | 概要 | 画面 | フェーズ |
|---|---|---|---|---|---|
| 1 | GET | `/health` | 稼働確認 | 共通 | 1 |
| 2 | GET | `/api/v1/symptoms` | 症状マスタの取得 | S04, S06 | 1 |
| 3 | GET | `/api/v1/records` | 記録一覧（月または日を指定） | S03, S05 | 1 |
| 4 | POST | `/api/v1/records` | 記録の作成 | S04 | 1 |
| 5 | GET | `/api/v1/records/{id}` | 記録の詳細 | S04, S06 | 1 |
| 6 | PUT | `/api/v1/records/{id}` | 記録の更新 | S04 | 1 |
| 7 | DELETE | `/api/v1/records/{id}` | 記録の削除 | S06 | 1 |
| 8 | GET | `/api/v1/stats` | グラフ用の集計 | S07 | 2 |
| 9 | GET | `/api/v1/analysis` | AI分析の状態・最新結果・送信内容の確認 | S08 | 3 |
| 10 | POST | `/api/v1/analysis` | AI分析の実行 | S08 | 3 |
| 11 | DELETE | `/api/v1/me` | 退会（全データ削除） | S09 | 4 |

※登録・ログイン・ログアウトは、フロントエンドが Supabase Auth と直接行うため API はない。
※グラフ用の集計は、画面の取得回数を減らすため1つの API（`/stats`）にまとめる。

---

## 3. データ型

### 3-1. Record（体調記録）

| 項目 | 型 | 説明 |
|---|---|---|
| id | string (uuid) | |
| recorded_at | string (datetime) | 記録日時 |
| record_date | string (date) | 記録日（日本時間） |
| overall | integer | 1〜3 |
| fatigue | integer | 1〜5 |
| mood | integer | 1〜5 |
| sleep_hours | number \| null | 0〜24、0.5刻み |
| sleep_quality | integer \| null | 1〜5 |
| note | string \| null | 最大1000文字 |
| symptoms | RecordSymptom[] | `symptom_id` 昇順 |
| created_at | string (datetime) | |
| updated_at | string (datetime) | |

### 3-2. RecordSymptom（記録ごとの症状）

| 項目 | 型 | 説明 |
|---|---|---|
| symptom_id | integer | 症状マスタのID |
| severity | integer | 1〜3 |
| duration | `"short"` \| `"half_day"` \| `"all_day"` \| null | 継続時間 |
| note | string \| null | 内容メモ（最大100文字） |

※症状名はレスポンスに含めず、フロントエンドが `/symptoms` の結果と ID で対応付ける（応答を小さく保つため）。

### 3-3. RecordInput（作成・更新のリクエスト）

| 項目 | 型 | 必須 | 検証 |
|---|---|---|---|
| recorded_at | string (datetime) | ○ | タイムゾーン付き。現在時刻＋5分以内。2000-01-01以降 |
| overall | integer | ○ | 1〜3 |
| fatigue | integer | ○ | 1〜5 |
| mood | integer | ○ | 1〜5 |
| sleep_hours | number \| null | - | 0〜24、0.5刻み |
| sleep_quality | integer \| null | - | 1〜5 |
| note | string \| null | - | 1000文字以内 |
| symptoms | RecordSymptomInput[] | - | 省略時は空配列。最大6件。`symptom_id` の重複不可 |

**RecordSymptomInput**

| 項目 | 型 | 必須 | 検証 |
|---|---|---|---|
| symptom_id | integer | ○ | 症状マスタに存在すること |
| severity | integer | ○ | 1〜3 |
| duration | string \| null | - | `short` / `half_day` / `all_day` |
| note | string \| null | 「その他」は必須 | 100文字以内。`requires_note = true` の症状では空不可 |

### 3-4. Analysis（AI分析結果）

| 項目 | 型 | 説明 |
|---|---|---|
| id | string (uuid) | |
| period_start | string (date) | 分析対象（直近7日）の開始日 |
| period_end | string (date) | 分析対象の終了日 |
| headline | string \| null | 1週間を表すひとこと |
| weather | object \| null | 体調天気。`first`・`second` は `晴れ` / `曇り` / `雨` |
| summary | string | 全体の要約 |
| findings | string[] | 気づき（3〜5件） |
| suggestions | object[] | 提案3件（`category`・`reason`・`action`・`timing`）。以前の形式では空 |
| suggestion | string \| null | 以前の形式の提案（新しい結果では null） |
| created_at | string (datetime) | 実行日時 |

---

## 4. エンドポイント詳細

### 4-1. GET /health

稼働確認。認証不要。DBには接続しない（Render のスリープ復帰の確認に使うため、軽量に保つ）。

**200**
```json
{ "status": "ok" }
```

### 4-2. GET /api/v1/symptoms

**200**
```json
{
  "items": [
    { "id": 1, "code": "headache", "name": "頭痛", "sort_order": 1, "requires_note": false },
    { "id": 99, "code": "other", "name": "その他", "sort_order": 99, "requires_note": true }
  ]
}
```
`sort_order` 昇順。

### 4-3. GET /api/v1/records

月単位（履歴画面）または日単位（ホーム画面の「今日の記録」）で取得する。

| クエリ | 型 | 説明 |
|---|---|---|
| month | `YYYY-MM` | 指定した月の記録 |
| date | `YYYY-MM-DD` | 指定した日の記録 |

- `month` と `date` は **どちらか一方のみ必須**（両方・どちらもなしは 422）
- 並び順：`recorded_at` 昇順（同じ日の記録が時系列になる）
- 件数の上限：1か月で最大310件（1日10件×31日）のため、ページングは行わない

**200**
```json
{ "items": [ /* Record */ ] }
```

### 4-4. POST /api/v1/records

**リクエスト**（RecordInput）
```json
{
  "recorded_at": "2026-11-15T08:30:00+09:00",
  "overall": 2,
  "fatigue": 4,
  "mood": 3,
  "sleep_hours": 6.5,
  "sleep_quality": 2,
  "note": "朝から少しだるい",
  "symptoms": [
    { "symptom_id": 2, "severity": 1, "duration": "half_day", "note": null },
    { "symptom_id": 99, "severity": 2, "duration": null, "note": "目の疲れ" }
  ]
}
```

**処理**

1. 入力値を検証する（3-3）
2. `recorded_at` の日本時間の日付で、同日の記録件数を数える。10件以上なら 409 `DAILY_RECORD_LIMIT`
3. 記録と症状を **1つのトランザクション** で保存する

**201**：作成した Record
**エラー**：401 / 409 / 422

### 4-5. GET /api/v1/records/{id}

**200**：Record
**エラー**：401 / 404

### 4-6. PUT /api/v1/records/{id}

全項目を置き換える（部分更新は行わない）。リクエストは POST と同じ RecordInput。

**処理**

1. 本人の記録であることを確認する（違えば 404）
2. 入力値を検証する
3. 記録日が変わる場合のみ、変更後の日付で件数上限を確認する
4. 1つのトランザクションで、記録を更新（`updated_at` を現在時刻に設定）し、症状を **全削除→再登録** する

**200**：更新後の Record
**エラー**：401 / 404 / 409 / 422

### 4-7. DELETE /api/v1/records/{id}

症状は CASCADE で同時に削除される。

**204**：本文なし
**エラー**：401 / 404

### 4-8. GET /api/v1/stats

グラフ画面用の集計。

| クエリ | 型 | 説明 |
|---|---|---|
| days | `7` \| `30` | 集計期間（今日を含む直近N日）。省略時は7 |

**200**
```json
{
  "period": { "start": "2026-11-09", "end": "2026-11-15" },
  "recorded_days": 5,
  "daily": [
    {
      "date": "2026-11-09",
      "record_count": 2,
      "overall_avg": 2.5,
      "fatigue_avg": 3.0,
      "mood_avg": 3.5,
      "sleep_hours": 7.0,
      "sleep_quality": 4
    },
    {
      "date": "2026-11-10",
      "record_count": 0,
      "overall_avg": null,
      "fatigue_avg": null,
      "mood_avg": null,
      "sleep_hours": null,
      "sleep_quality": null
    }
  ],
  "symptoms": [
    { "symptom_id": 2, "name": "鼻の不調", "count": 3 },
    { "symptom_id": 1, "name": "頭痛", "count": 1 }
  ]
}
```

- `daily`：期間内の **全日付** を日付昇順で返す（記録がない日は値を `null`）。グラフで欠けている日を表現するため
- 平均値は小数第1位で四捨五入する
- `sleep_hours` / `sleep_quality`：その日の最も早い入力値（[db-design.md](db-design.md) 5章）
- `symptoms`：記録のある症状のみ、件数の多い順（同数は `sort_order` 順）
- `recorded_days` が3未満の場合、フロントエンドはグラフの代わりに記録を促すメッセージを表示する

**エラー**：401 / 422（days が 7・30 以外）

### 4-9. GET /api/v1/analysis

AI分析画面の表示用。最新の結果・今日の実行可否・AIへ送信する内容（同意画面用）をまとめて返す。

**200**
```json
{
  "latest": { /* Analysis または null */ },
  "can_run": false,
  "reason": "ALREADY_RUN_TODAY",
  "recorded_days": 5,
  "payload_preview": { /* 4-11 の送信データと同じ内容 */ }
}
```

| reason | 意味 |
|---|---|
| null | 実行可能（`can_run = true`） |
| `ALREADY_RUN_TODAY` | 今日は実行済み |
| `INSUFFICIENT_DATA` | 直近7日の記録日が3日未満 |

- 実行できない場合、`payload_preview` は `null`

**エラー**：401

### 4-10. POST /api/v1/analysis

**リクエスト**
```json
{ "consent": true }
```
`consent` が `true` でない場合は 422（送信内容への同意を明示的に受け取るため）。

**処理**

1. 今日の分析結果があれば、AIを呼ばずに 429 `ANALYSIS_LIMIT_REACHED`
2. 直近7日・前の7日の集計を作成する（`/stats` と同じ集計処理を共用）
3. 直近7日の記録日が3日未満なら 422 `INSUFFICIENT_DATA`
4. 集計データ（4-11）を Gemini API に送信する（タイムアウト30秒）
5. 応答を検証する（JSON形式・項目数・禁止表現）。不正な場合は 503 `AI_UNAVAILABLE`
6. `ai_analyses` に保存する。一意制約違反（同時実行）の場合は 429

**201**：Analysis
**エラー**：401 / 422 / 429 / 503

### 4-11. AIへの送信データ

```json
{
  "current_period": {
    "start": "2026-11-09",
    "end": "2026-11-15",
    "daily": [
      { "date": "2026-11-09", "overall_avg": 2.5, "fatigue_avg": 3.0, "mood_avg": 3.5, "sleep_hours": 7.0, "sleep_quality": 4 }
    ],
    "symptom_counts": { "鼻の不調": 3, "頭痛": 1 }
  },
  "previous_period": {
    "start": "2026-11-02",
    "end": "2026-11-08",
    "daily": [],
    "symptom_counts": {}
  },
  "weather": { "first": "曇り", "second": "晴れ" },
  "insights": ["疲労度の平均は、睡眠7時間以上の日（5日）が2.4、睡眠7時間未満の日（4日）が4.0"],
  "previous_advice_categories": ["睡眠", "休息", "気分転換"]
}
```

- `insights` は Python で計算した文。比較する日数や差が足りない項目は含めない

- 記録がない日は `daily` に含めない（送信量の削減）
- **含めない情報**：自由記述、症状の内容メモ、ユーザーID、メールアドレス、記録の時刻
- 各値の意味（段階の向きなど）と出力の制約（医療診断をしない等）は、システムプロンプト側で固定で指示する
- この内容をそのまま `payload_preview` として画面に表示する

### 4-12. DELETE /api/v1/me

退会。Supabase Auth の管理API（Secret Key を使用）で本人のユーザーを削除する。関連データは CASCADE で削除される。

**204**：本文なし（フロントエンドはセッションを破棄してログイン画面へ遷移する）
**エラー**：401 / 500

---

## 5. その他の仕様

### 5-1. CORS

- 許可するオリジンは環境変数 `CORS_ORIGINS`（カンマ区切り）で指定する
- 開発：`http://localhost:5173`、本番：Vercel の本番URLのみ（プレビューURLは許可しない）
- 許可メソッド：GET / POST / PUT / DELETE、許可ヘッダー：Authorization / Content-Type

### 5-2. サーバー起動待ち（Render のスリープ対策）

- フロントエンドは、応答に5秒以上かかる場合に「サーバーを起動しています」と表示する
- 通信エラー時は TanStack Query の再試行機能で自動的に再試行する（401・4xx は再試行しない）

### 5-3. 対象外（MVPでは実装しない）

- 一般的なリクエスト数の制限（AI分析の1日1回制限のみ実装）
- ページング
- 部分更新（PATCH）
- APIのバージョン併存（`/api/v1` は将来の変更に備えた命名のみ）
