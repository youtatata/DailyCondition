-- 初期スキーマ（docs/db-design.md 7-1）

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
