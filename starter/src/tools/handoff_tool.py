"""TODO(Day4-T6): 工单创建与结构化转人工工具（从零实现）。

契约要求：
- `transfer_to_human` 必须拒绝空 `summary` 或空 `reason_code`（禁止空心化转人工，返回 400）；
- 按 `SKILL_GROUP_BY_REASON` 映射技能组并记录审计日志。
"""

from __future__ import annotations

from typing import Any

from core.audit_logger import AuditLogger
from core.config import RuntimeConfig
from core.db import DatabaseManager
from rules.fsm_gateway import FSMGateway
from tools.base import SessionContext

SKILL_GROUP_BY_REASON = {
    "ERR_API_TIMEOUT": "LOGISTICS_SUPPORT",
    "SEC_PROMPT_INJECTION": "RISK_SECURITY",
    "SEC_HORIZONTAL_IDOR": "RISK_SECURITY",
    "RULE_SPECIAL_CATEGORY": "AFTER_SALES_SENIOR",
    "RULE_USED_ITEM_AUDIT": "AFTER_SALES_SENIOR",
    "GATE_HIGH_VALUE_APPROVAL": "RISK_FINANCE",
    "USER_EXPLICIT_REQUEST": "CUSTOMER_CARE_SENIOR",
}


def create_customer_ticket(
    db: DatabaseManager,
    fsm: FSMGateway,
    audit: AuditLogger,
    config: RuntimeConfig,
    customer_id: str,
    issue: str,
    ctx: SessionContext,
    *,
    order_id: str | None = None,
    reason_code: str = "GENERAL_FOLLOW_UP",
) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T6): 请实现受控客服工单创建工具")


def transfer_to_human(
    db: DatabaseManager,
    fsm: FSMGateway,
    audit: AuditLogger,
    config: RuntimeConfig,
    session_id: str,
    reason_code: str,
    summary: str,
    ctx: SessionContext,
) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T6): 请实现防空摘要的结构化转人工工具")
