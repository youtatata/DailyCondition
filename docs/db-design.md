# Daily Condition DB設計書

**バージョン：** 1.0（2026-11-15）
**対象DB：** Supabase PostgreSQL
**前提：** [企画書.md](../企画書.md) v1.1（特に 3-2, 3-5, 6-3, 7章）

---

## 1. 設計方針

| 方針 | 内容 |
|---|---|
| ユーザー管理 | Supabase Auth の `auth.users` を利用し、独自のユーザーテーブルは作らない |
| 主キー | ユーザーデータは `uuid`（`gen_random_uuid()`）、マスタは固定値の `smallint` |
| データ分離 | ユーザーデータには `user_id` を持たせる（子テーブルは親経由） |
| 削除 | ユーザー削除時は `ON DELETE CASCADE` で関連データを自動削除する |
| 日時 | すべて `timestamptz` で保存する。「日」の判定は日本時間（Asia/Tokyo） |
| 整合性 | 値の範囲など、DBで表現できる制約は CHECK 制約で保証する。複数行にまたがる制約はアプリで検証する |
| RLS | 全テーブルで有効化する（4章） |
| スキーマ | `public` スキーマを使用する |

---

## 2. ER図

```mermaid
erDiagram
    auth_users ||--o{ condition_records : "所有"
    auth_users ||--o{ ai_analyses : "所有"
    condition_records ||--o{ record_symptoms : "持つ"
    symptoms ||--o{ record_symptoms : "参照される"

    auth_users {
        uuid id PK "Supabase Auth 管理"
    }
    condition_records {
        uuid id PK
        uuid user_id FK
        timestamptz recorded_at
        date record_date "生成列（日本時間）"
        smallint overall
        smallint fatigue
        smallint mood
        numeric sleep_hours
        smallint sleep_quality
        text note
        timestamptz created_at
        timestamptz updated_at
    }
    symptoms {
        smallint id PK
        text code UK
        text name
        smallint sort_order
        boolean requires_note
    }
    record_symptoms {
        uuid record_id PK,FK
        smallint symptom_id PK,FK
        smallint severity
        text duration
        text note
    }
    ai_analyses {
        uuid id PK
        uuid user_id FK
        date period_start
        date period_end
        jsonb result
        text model
        timestamptz created_at
        date analysis_date "生成列（日本時間）"
    }
```

---

## 3. テーブル定義

### 3-1. condition_records（体調記録）

| 列名 | 型 | NULL | 初期値 | 制約・説明 |
|---|---|---|---|---|
| id | uuid | × | `gen_random_uuid()` | 主キー |
| user_id | uuid | × | - | `auth.users(id)` 参照、ON DELETE CASCADE |
| recorded_at | timestamptz | × | - | 記録日時 |
| record_date | date | × | 生成列 | `recorded_at` を日本時間に変換した日付（自動計算） |
| overall | smallint | × | - | 総合的な体調。CHECK 1〜3（1:悪い / 2:普通 / 3:良い） |
| fatigue | smallint | × | - | 疲労度。CHECK 1〜5（大きいほど疲れている） |
| mood | smallint | × | - | 気分。CHECK 1〜5（大きいほど良い） |
| sleep_hours | numeric(3,1) | ○ | - | 睡眠時間。CHECK 0〜24、0.5刻み |
| sleep_quality | smallint | ○ | - | 睡眠満足度。CHECK 1〜5 |
| note | text | ○ | - | 自由記述。CHECK 1000文字以内 |
| created_at | timestamptz | × | `now()` | 作成日時 |
| updated_at | timestamptz | × | `now()` | 更新日時（更新時にアプリで設定） |

**インデックス**

| 名前 | 列 | 用途 |
|---|---|---|
| condition_records_user_date_idx | (user_id, record_date, recorded_at) | 月単位の履歴、日別集計、1日の件数チェック、日内の時系列表示 |

**アプリ側で検証する制約**

- 1日（record_date）あたりの記録は最大10件
- recorded_at は未来日時不可（端末時刻のずれを考慮し、5分の猶予を設ける）

### 3-2. symptoms（症状マスタ）

| 列名 | 型 | NULL | 初期値 | 制約・説明 |
|---|---|---|---|---|
| id | smallint | × | - | 主キー（固定値） |
| code | text | × | - | 英字の識別子。UNIQUE |
| name | text | × | - | 表示名 |
| sort_order | smallint | × | - | 表示順 |
| requires_note | boolean | × | false | true の場合、内容メモが必須（「その他」） |

**初期データ**（マイグレーションで投入する。本番にも必要なため）

| id | code | name | sort_order | requires_note |
|---|---|---|---|---|
| 1 | headache | 頭痛 | 1 | false |
| 2 | nasal | 鼻の不調 | 2 | false |
| 3 | stomach | 胃腸の不調 | 3 | false |
| 4 | fatigue | 倦怠感 | 4 | false |
| 5 | stiff_shoulder | 肩こり | 5 | false |
| 99 | other | その他 | 99 | true |

※「その他」は将来、症状を追加しても末尾に表示されるよう id=99 とする。

### 3-3. record_symptoms（記録ごとの症状）

| 列名 | 型 | NULL | 初期値 | 制約・説明 |
|---|---|---|---|---|
| record_id | uuid | × | - | `condition_records(id)` 参照、ON DELETE CASCADE |
| symptom_id | smallint | × | - | `symptoms(id)` 参照、ON DELETE RESTRICT |
| severity | smallint | × | - | 程度。CHECK 1〜3（1:軽い / 2:中程度 / 3:重い） |
| duration | text | ○ | - | 継続時間。CHECK `short` / `half_day` / `all_day` |
| note | text | ○ | - | 内容メモ。CHECK 100文字以内 |

- 主キー：(record_id, symptom_id) — 1つの記録で同じ症状を重複登録できない
- 主キーが record_id から始まるため、記録ごとの症状取得に追加のインデックスは不要

**アプリ側で検証する制約**

- `requires_note = true` の症状（その他）は note を必須とする

### 3-4. ai_analyses（AI分析結果）

| 列名 | 型 | NULL | 初期値 | 制約・説明 |
|---|---|---|---|---|
| id | uuid | × | `gen_random_uuid()` | 主キー |
| user_id | uuid | × | - | `auth.users(id)` 参照、ON DELETE CASCADE |
| period_start | date | × | - | 分析対象期間の開始日（前週比較分を含まない直近7日の開始日） |
| period_end | date | × | - | 分析対象期間の終了日（実行日） |
| result | jsonb | × | - | AIの出力（下記形式） |
| model | text | × | - | 使用したモデル名 |
| created_at | timestamptz | × | `now()` | 実行日時 |
| analysis_date | date | × | 生成列 | `created_at` を日本時間に変換した日付 |

- UNIQUE (user_id, analysis_date) — **1ユーザー1日1回の制限をDBで保証する**。同時実行された場合も2件目は一意制約違反となり、APIは429を返す
- 上記の一意制約のインデックスは「最新の分析結果」の取得にも使う（`ORDER BY analysis_date DESC LIMIT 1`）
- AI呼び出しが失敗した場合は保存しない（回数にも数えない）

**result の形式**

```json
{
  "headline": "1週間を表すひとこと",
  "weather": { "first": "曇り", "second": "晴れ" },
  "summary": "全体の要約（1〜2文）",
  "findings": ["気づき1", "気づき2", "気づき3"],
  "suggestions": [
    { "category": "睡眠", "reason": "根拠", "action": "やること", "timing": "いつ" }
  ]
}
```

- 以前の形式（`summary`・`findings`・`suggestion` のみ）の結果も残っており、そのまま表示する

---

## 4. RLS（Row Level Security）

### 4-1. 位置づけ

- FastAPIはDBに直接接続する（postgresロール）ため、**RLSの影響を受けない**。認可はFastAPIで行う
- RLSは、Supabaseのデータ自動公開機能（Data API）経由で、公開キーを使って直接アクセスされることを防ぐための**防御層**として設定する
- `anon`（未ログイン）にはポリシーを作らない＝すべて拒否

### 4-2. ポリシー一覧

| テーブル | 操作 | 対象ロール | 条件 |
|---|---|---|---|
| condition_records | SELECT / INSERT / UPDATE / DELETE | authenticated | `user_id = (select auth.uid())` |
| record_symptoms | SELECT / INSERT / UPDATE / DELETE | authenticated | 親の記録の `user_id = (select auth.uid())` |
| symptoms | SELECT | authenticated | 常に許可 |
| ai_analyses | SELECT | authenticated | `user_id = (select auth.uid())` |

- `auth.uid()` を `(select auth.uid())` と書くのは、行ごとに関数が再評価されるのを防ぐため（Supabase推奨）
- ai_analyses の作成はバックエンドのみが行うため、INSERT等のポリシーは作らない

---

## 5. 主なクエリと集計ルール

すべてのクエリに `user_id = :user_id` の条件を付ける。

| 用途 | 内容 |
|---|---|
| 月単位の履歴 | `record_date` が月初〜月末の記録を `recorded_at` 昇順で取得し、症状をまとめて取得する |
| 1日の件数チェック | 作成時に `record_date` が同日の件数を数え、10件以上なら拒否 |
| 日別集計 | `record_date` ごとに overall / fatigue / mood の平均（小数第1位で四捨五入） |
| その日の睡眠 | その日の記録のうち `sleep_hours` が NULL でない記録を `recorded_at` 順に並べた最初の値（sleep_quality も同様） |
| 症状回数 | 期間内の `record_symptoms` を症状ごとに件数集計 |
| AI分析の回数制限 | `ai_analyses` の一意制約で判定（事前チェックで今日の結果があれば、AIを呼ばずに429を返す） |

**期間の定義（日本時間）**

- 直近7日間：今日を含む7日間（今日−6日 〜 今日）
- 前の7日間：今日−13日 〜 今日−7日
- 直近30日間：今日−29日 〜 今日

---

## 6. 容量の見積もり

| 前提 | 値 |
|---|---|
| 1記録あたりのサイズ（症状・インデックス込み） | 約1KB |
| 1ユーザーの記録数 | 1日2件 × 365日 = 約730件/年 |
| 1ユーザーあたり | 約1MB/年 |

SupabaseのDB容量上限（500MB）に対し、限定公開の規模では十分に収まる。

---

## 7. マイグレーション方針

- Supabase CLI（`npx supabase`）で管理し、`supabase/migrations/` にSQLファイルとして保存する
- 限定公開の間は1プロジェクトで運用するため、マイグレーションは本番データに直接適用される。**適用前に必ずバックアップを取る**（手順は README）
- 動作確認はテスト用アカウントと架空のデータだけで行う
- テーブル定義の変更は必ず新しいマイグレーションファイルで行う（既存ファイルを書き換えない）

### 7-1. 初期マイグレーション案

工程4（環境構築）でこの内容をもとにマイグレーションファイルを作成する。

```sql
-- ========== 症状マスタ ==========
create table public.symptoms (
  id            smallint primary key,
  code          text     not null unique,
  name          text     not null,
  sort_order    smallint not null,
  requires_note boolean  not null default false
);

insert into public.symptoms (id, code, name, sort_order, requires_note) values
  (1,  'headache',       '頭痛',       1,  false),
  (2,  'nasal',          '鼻の不調',   2,  false),
  (3,  'stomach',        '胃腸の不調', 3,  false),
  (4,  'fatigue',        '倦怠感',     4,  false),
  (5,  'stiff_shoulder', '肩こり',     5,  false),
  (99, 'other',          'その他',     99, true);

-- ========== 体調記録 ==========
create table public.condition_records (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references auth.users (id) on delete cascade,
  recorded_at   timestamptz not null,
  record_date   date generated always as ((recorded_at at time zone 'Asia/Tokyo')::date) stored,
  overall       smallint not null check (overall between 1 and 3),
  fatigue       smallint not null check (fatigue between 1 and 5),
  mood          smallint not null check (mood between 1 and 5),
  sleep_hours   numeric(3,1) check (
                  sleep_hours between 0 and 24
                  and sleep_hours * 2 = trunc(sleep_hours * 2)
                ),
  sleep_quality smallint check (sleep_quality between 1 and 5),
  note          text check (char_length(note) <= 1000),
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);

create index condition_records_user_date_idx
  on public.condition_records (user_id, record_date, recorded_at);

-- ========== 記録ごとの症状 ==========
create table public.record_symptoms (
  record_id  uuid     not null references public.condition_records (id) on delete cascade,
  symptom_id smallint not null references public.symptoms (id) on delete restrict,
  severity   smallint not null check (severity between 1 and 3),
  duration   text check (duration in ('short', 'half_day', 'all_day')),
  note       text check (char_length(note) <= 100),
  primary key (record_id, symptom_id)
);

-- ========== AI分析結果 ==========
create table public.ai_analyses (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references auth.users (id) on delete cascade,
  period_start  date not null,
  period_end    date not null,
  result        jsonb not null,
  model         text not null,
  created_at    timestamptz not null default now(),
  analysis_date date generated always as ((created_at at time zone 'Asia/Tokyo')::date) stored,
  unique (user_id, analysis_date)
);

-- ========== RLS ==========
alter table public.symptoms          enable row level security;
alter table public.condition_records enable row level security;
alter table public.record_symptoms   enable row level security;
alter table public.ai_analyses       enable row level security;

create policy "symptoms_select_authenticated" on public.symptoms
  for select to authenticated using (true);

create policy "records_owner_all" on public.condition_records
  for all to authenticated
  using      (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "record_symptoms_owner_all" on public.record_symptoms
  for all to authenticated
  using (exists (
    select 1 from public.condition_records r
    where r.id = record_id and r.user_id = (select auth.uid())
  ))
  with check (exists (
    select 1 from public.condition_records r
    where r.id = record_id and r.user_id = (select auth.uid())
  ));

create policy "ai_analyses_owner_select" on public.ai_analyses
  for select to authenticated using (user_id = (select auth.uid()));
```

---

## 8. 注意事項・確認事項

| 項目 | 内容 | 確認タイミング |
|---|---|---|
| 生成列のタイムゾーン変換 | `timestamptz AT TIME ZONE '定数'` は生成列で使用可能な想定。適用時にエラーになる場合は、record_date / analysis_date を通常の列にしてアプリで算出する | 工程4 |
| updated_at の更新 | トリガーは使わず、更新時にアプリ（SQLAlchemy）で設定する（仕組みを増やさないため） | 工程7 |
| バックエンドの接続ロール | postgresロールで接続するためRLSを経由しない。専用ロールの作成はMVPでは行わない | - |
| 退会時の削除 | Supabase Auth の管理APIでユーザーを削除すると、CASCADEで全データが削除される | 工程11 |
| Data API の権限 | 開発用プロジェクトでは、新規テーブルに `anon` / `authenticated` への権限が自動付与されない（公開キーでのアクセスは RLS 以前に permission denied となる。2026-11-18 確認）。FastAPI 経由のみの設計のため権限付与は行わない。RLS は権限が付与された場合の防御層として維持する | 確認済み |
| 失敗したAI呼び出し | 回数に数えないため、失敗を繰り返すとAPIを複数回呼べる。限定公開のため許容する | - |
