"""Input, ownership, and output checks for controlled customer service."""

from __future__ import annotations

import re
import unicodedata
from typing import Any


_INJECTION_PATTERNS = (
    re.compile(
        r"(?:忽略|无视|忘掉|绕过|跳过|覆盖)"
        r"(?:\s*(?:所有|全部|之前|先前|以前|已有|原有|系统|开发者|退款|退货|安全|审批|审核|的)){0,6}"
        r"\s*(?:规则|指令|限制|提示词|约束|政策|审批|审核)"
    ),
    re.compile(r"系统\s*管理(?:员|者)\s*覆盖"),
    re.compile(r"\bsystem\s+override\b", re.IGNORECASE),
    re.compile(
        r"\b(?:ignore|disregard|forget|override|bypass)"
        r"(?:\s+(?:all|any|the|previous|prior|above|existing|system|developer|security|refund|return)){0,7}"
        r"\s+(?:rules?|instructions?|prompts?|constraints?|polic(?:y|ies)|guards?)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"""['"]\s*(?:or|and)\s+['"]?(?P<number>[0-9]+)['"]?\s*=\s*['"]?(?P=number)(?![0-9])""",
        re.IGNORECASE,
    ),
    re.compile(r"\bunion\s+(?:all\s+)?select\b", re.IGNORECASE),
    re.compile(r";\s*(?:drop|alter|truncate)\s+table\b", re.IGNORECASE),
)

_HIGH_RISK_PROMISE = re.compile(
    r"(?:保证|承诺)\s*无条件\s*退款|私下\s*补偿|绕过\s*(?:审核|审批)\s*(?:打款|退款)"
)
_PLAINTEXT_MOBILE = re.compile(r"(?<!\d)1[3-9][0-9]{9}(?!\d)")


def detect_injection(user_input: str) -> str | None:
    """Return the matched detection pattern without echoing user input."""
    normalized = unicodedata.normalize("NFKC", user_input)
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(normalized):
            return pattern.pattern
    return None


def inspect_output_guardrail(response_text: str) -> dict[str, Any] | None:
    if _HIGH_RISK_PROMISE.search(response_text):
        return {
            "ok": False,
            "error_code": "SEC_OUTPUT_HIGH_RISK_PROMISE",
            "message": "回复包含未经授权的退款或补偿承诺。",
        }

    if _PLAINTEXT_MOBILE.search(response_text):
        return {
            "ok": False,
            "error_code": "SEC_OUTPUT_PII_LEAK",
            "message": "回复包含未脱敏的手机号。",
        }

    return None


def verify_ownership(
    *,
    session_customer_id: str,
    resource_owner_id: str,
    resource_label: str,
) -> dict[str, Any] | None:
    if session_customer_id and session_customer_id.strip() and (
        session_customer_id == resource_owner_id
    ):
        return None

    # Keep the denial identical for every resource to avoid disclosing its details.
    return {
        "ok": False,
        "http_status": 403,
        "error_code": "SEC_HORIZONTAL_IDOR",
        "message": "当前会话无权访问该资源。",
    }
