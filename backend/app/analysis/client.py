"""Gemini API の呼び出し。"""

import logging
from collections.abc import Callable

from app.analysis.output import AiOutput, InvalidAiOutputError, parse_ai_output
from app.analysis.prompt import SYSTEM_PROMPT, build_user_prompt
from app.core.config import get_settings
from app.schemas.analysis import AnalysisPayload

logger = logging.getLogger(__name__)

GEMINI_MODEL = "gemini-3.5-flash-lite"
REQUEST_TIMEOUT_MS = 30_000
# 回数制限を消費しないよう、失敗しても自動では再試行しない
MAX_ATTEMPTS = 1
# 毎回似た文章にならないよう、ある程度の幅を持たせる
TEMPERATURE = 0.7
MAX_OUTPUT_TOKENS = 4096

AnalysisGenerator = Callable[[AnalysisPayload], AiOutput]


class AiUnavailableError(Exception):
    """AI サービスを利用できない、または出力を表示できない。"""


def generate_analysis(payload: AnalysisPayload) -> AiOutput:
    """集計データを Gemini に送り、検証済みの文章を返す。"""
    api_key = get_settings().gemini_api_key
    if not api_key:
        raise AiUnavailableError("GEMINI_API_KEY is not set")

    # SDK は読み込みが重いため、AI分析を実行するときだけ読み込む（他機能の起動に影響させない）
    from google import genai
    from google.genai import types

    try:
        with genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=REQUEST_TIMEOUT_MS,
                retry_options=types.HttpRetryOptions(attempts=MAX_ATTEMPTS),
            ),
        ) as client:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=build_user_prompt(payload),
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_json_schema=AiOutput.model_json_schema(),
                    temperature=TEMPERATURE,
                    max_output_tokens=MAX_OUTPUT_TOKENS,
                ),
            )
        return parse_ai_output(response.text)
    except InvalidAiOutputError as exc:
        # 体調に関する内容をログに残さないよう、理由だけを記録する
        logger.warning("Gemini output rejected: %s", exc)
        raise AiUnavailableError("invalid output") from exc
    except Exception as exc:
        logger.warning("Gemini request failed: %s", type(exc).__name__)
        raise AiUnavailableError("request failed") from exc


def get_analysis_generator() -> AnalysisGenerator:
    """FastAPI の依存性注入用（テストでは偽物に差し替える）。"""
    return generate_analysis
