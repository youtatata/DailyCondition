"""AI の出力の形式と内容の検証（企画書 3-5「AIの制約」）。"""

import re

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.schemas.analysis import Suggestion

MIN_FINDINGS = 3
MAX_FINDINGS = 5
SUGGESTION_COUNT = 3
MAX_HEADLINE_LENGTH = 60
MAX_SUMMARY_LENGTH = 300
MAX_ITEM_LENGTH = 200

# 診断・病名の断定・薬や治療の指示・因果の断定にあたる表現。含まれる場合は結果を表示しない
FORBIDDEN_PATTERN = re.compile(
    r"診断|治療|処方|服用|服薬|投薬|薬を|サプリ|漢方|疑いがあ|[病症]です|[病症]でしょう"
    r"|うつ病|不眠症|睡眠障害|適応障害|自律神経失調|片頭痛|偏頭痛|貧血|副鼻腔炎|胃腸炎|花粉症"
    r"|インフルエンザ|風邪|が原因です|のせいです"
)


class InvalidAiOutputError(Exception):
    """AI の出力が形式または内容の条件を満たさない。"""


class AiOutput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    headline: str = Field(min_length=1, max_length=MAX_HEADLINE_LENGTH)
    summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    findings: list[str] = Field(min_length=MIN_FINDINGS, max_length=MAX_FINDINGS)
    suggestions: list[Suggestion] = Field(min_length=SUGGESTION_COUNT, max_length=SUGGESTION_COUNT)


def _item_texts(output: AiOutput) -> list[str]:
    """見出しと要約を除く、すべての文章。"""
    texts = list(output.findings)
    for suggestion in output.suggestions:
        texts += [suggestion.reason, suggestion.action, suggestion.timing]
    return texts


def parse_ai_output(text: str | None) -> AiOutput:
    """AI の応答（JSON 文字列）を検証して返す。問題があれば InvalidAiOutputError。"""
    try:
        output = AiOutput.model_validate_json(text or "")
    except ValidationError as exc:
        raise InvalidAiOutputError("invalid format") from exc

    output = output.model_copy(update={"findings": [item.strip() for item in output.findings]})
    items = _item_texts(output)
    if any(not item or len(item) > MAX_ITEM_LENGTH for item in items):
        raise InvalidAiOutputError("invalid item")
    if any(FORBIDDEN_PATTERN.search(item) for item in [output.headline, output.summary, *items]):
        raise InvalidAiOutputError("forbidden expression")
    return output
