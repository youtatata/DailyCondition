"""API 仕様（OpenAPI）を frontend/openapi.json に書き出す。

フロントエンドの型はこのファイルから生成する（frontend で `npm run gen:api`）。
API の入出力を変更したら、このスクリプトを実行してから型を生成し直す。

実行（backend ディレクトリで）: .venv/Scripts/python -m scripts.export_openapi
"""

import json
from pathlib import Path

from app.main import app

OUTPUT_PATH = Path(__file__).resolve().parents[2] / "frontend" / "openapi.json"
JSON_INDENT = 2


def main() -> None:
    content = json.dumps(app.openapi(), ensure_ascii=False, indent=JSON_INDENT) + "\n"
    OUTPUT_PATH.write_text(content, encoding="utf-8")
    print(f"書き出しました: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
