"""AI の出力の形式と内容の検証（企画書 3-5「AIの制約」）。"""

import re

from pydantic import BaseModel, ConfigDict, Field, ValidationError

MIN_FINDINGS = 3
MAX_FINDINGS = 5
MAX_SUMMARY_LENGTH = 300
MAX_ITEM_LENGTH = 200

# 診断・病名の断定・薬や治療の指示・因果の断定にあたる表現。含まれる場合は結果を表示しない
FORBIDDEN_PATTERN = re.compile(
    r"診断|治療|処方|服用|服薬|投薬|薬を|疑いがあ|[病症]です|[病症]でしょう"
    r"|うつ病|不眠症|睡眠障害|適応障害|自律神経失調|片頭痛|偏頭痛|貧血|副鼻腔炎|胃腸炎|花粉症"
    r"|インフルエンザ|風邪|が原因です|のせいです"
)


class InvalidAiOutputError(Exception):
    """AI の出力が形式または内容の条件を満たさない。"""


class AiOutput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    findings: list[str] = Field(min_length=MIN_FINDINGS, max_length=MAX_FINDINGS)
    suggestion: str = Field(min_length=1, max_length=MAX_ITEM_LENGTH)


def parse_ai_output(text: str | None) -> AiOutput:
    """AI の応答（JSON 文字列）を検証して返す。問題があれば InvalidAiOutputError。"""
    try:
        output = AiOutput.model_validate_json(text or "")
    except ValidationError as exc:
        raise InvalidAiOutputError("invalid format") from exc

    items = [item.strip() for item in output.findings]
    if any(not item or len(item) > MAX_ITEM_LENGTH for item in items):
        raise InvalidAiOutputError("invalid finding")
    if any(FORBIDDEN_PATTERN.search(item) for item in [output.summary, output.suggestion, *items]):
        raise InvalidAiOutputError("forbidden expression")
    return output.model_copy(update={"findings": items})
