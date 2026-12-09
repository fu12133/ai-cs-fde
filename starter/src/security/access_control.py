"""TODO(Day3-T4): 通用输入防注入、水平越权（IDOR）与输出安全护栏底座（从零实现）。

契约要求（详见 docs_spec/02 & 03）：
1. `detect_injection(user_input)`: 识别 Prompt 注入或 SQL 注入指令，命中返回匹配的模式字符串，安全文本返回 None。
2. `verify_ownership(*, session_customer_id, resource_owner_id, resource_label)`: 若属主不匹配，返回含 `ok=False, http_status=403, error_code="SEC_HORIZONTAL_IDOR"` 的字典，匹配返回 None。
3. `inspect_output_guardrail(response_text)`: 检测未授权高风险承诺（`error_code="SEC_OUTPUT_HIGH_RISK_PROMISE"`）与未脱敏 11 位明文手机号（`error_code="SEC_OUTPUT_PII_LEAK"`），已脱敏如 `138****1234` 放行返回 None。
"""

from __future__ import annotations

from typing import Any


def detect_injection(user_input: str) -> str | None:
    raise NotImplementedError("TODO(Day3-T4): 请实现输入侧 Prompt/SQL 注入检测")


def inspect_output_guardrail(response_text: str) -> dict[str, Any] | None:
    raise NotImplementedError("TODO(Day3-T4): 请实现输出侧高风险承诺与 PII 脱敏护栏")


def verify_ownership(
    *,
    session_customer_id: str,
    resource_owner_id: str,
    resource_label: str,
) -> dict[str, Any] | None:
    raise NotImplementedError("TODO(Day3-T4): 请实现水平越权校验（403 SEC_HORIZONTAL_IDOR）")
