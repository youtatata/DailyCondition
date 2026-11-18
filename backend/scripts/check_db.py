"""DB 接続とマイグレーション適用結果を確認する（開発用）。

実行方法（backend ディレクトリで）:
    .venv/Scripts/python -m scripts.check_db
"""

from sqlalchemy import text

from app.core.db import get_engine

EXPECTED_TABLES = ("ai_analyses", "condition_records", "record_symptoms", "symptoms")
EXPECTED_SYMPTOM_COUNT = 6
GENERATED_COLUMNS = (("condition_records", "record_date"), ("ai_analyses", "analysis_date"))
# UTC 2026-11-15 23:30 は日本時間では 11/16
TIMEZONE_SAMPLE = ("2026-11-15T23:30:00Z", "2026-11-16")


def main() -> None:
    with get_engine().connect() as conn:
        print("接続: OK")

        tables = conn.execute(
            text(
                "select c.relname, c.relrowsecurity from pg_class c "
                "join pg_namespace n on n.oid = c.relnamespace "
                "where n.nspname = 'public' and c.relkind = 'r' order by c.relname"
            )
        ).all()
        rls = {name: enabled for name, enabled in tables}
        for name in EXPECTED_TABLES:
            state = "なし" if name not in rls else ("RLS有効" if rls[name] else "RLS無効")
            print(f"テーブル {name}: {state}")

        if "symptoms" in rls:
            count = conn.execute(text("select count(*) from public.symptoms")).scalar_one()
            print(f"症状マスタ: {count}件（期待値 {EXPECTED_SYMPTOM_COUNT}件）")

        for table, column in GENERATED_COLUMNS:
            generated = conn.execute(
                text(
                    "select is_generated from information_schema.columns "
                    "where table_schema = 'public' and table_name = :t and column_name = :c"
                ),
                {"t": table, "c": column},
            ).scalar_one_or_none()
            print(f"生成列 {table}.{column}: {generated or 'なし'}")

        sample_utc, expected_date = TIMEZONE_SAMPLE
        actual = conn.execute(
            text("select ((cast(:ts as timestamptz)) at time zone 'Asia/Tokyo')::date::text"),
            {"ts": sample_utc},
        ).scalar_one()
        print(f"日本時間の日付変換: {actual}（期待値 {expected_date}）")


if __name__ == "__main__":
    main()
