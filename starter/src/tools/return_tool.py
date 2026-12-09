"""TODO(Day4-T6): 受控退货退款申请工具（从零实现）。

契约要求：
- 校验 FSM 准入、订单存在性（404）、属主一致性（403 IDOR）、签收前置（409）；
- 调用 `rules.evaluate_after_sales_eligibility(...)` 检查 R001–R005；
- 命中 R005（高额 >= 100000 分）时挂载 `gate.create_approval(...)`，返回 `current_status="STATUS_PENDING_APPROVAL"`, `decision_gate="DG-001"`, `approval_id`；
- 命中 R001–R004 硬拒绝/转人工规则时绝不自动退款；全绿时生成退货单并记审计。
"""

from __future__ import annotations

from typing import Any

from core.audit_logger import AuditLogger
from core.config import RuntimeConfig
from core.db import DatabaseManager
from core.decision_gate import DecisionGateManager
from rules.fsm_gateway import FSMGateway
from rules.rule_engine import RuleEngine
from tools.base import SessionContext


def create_return_request(
    db: DatabaseManager,
    fsm: FSMGateway,
    rules: RuleEngine,
    gate: DecisionGateManager,
    audit: AuditLogger,
    config: RuntimeConfig,
    order_id: str,
    reason: str,
    ctx: SessionContext,
) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T6): 请实现受控退货工具（挂载规则引擎与 DG-001 审批门）")
