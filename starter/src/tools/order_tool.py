"""TODO(Day4-T6): 客户档案与订单查询受控工具（从零实现）。

契约要求：
- 调用前校验 `ensure_fsm_tool_allowed`；
- 查询他人客户/订单必须触发 `verify_ownership` / 403 `SEC_HORIZONTAL_IDOR` 并写入 `ctx.security_events` 与 `audit`；
- 资源不存在返回 `http_status=404`；成功返回 `http_status=200` 并通过 `record_tool` 记录结果。
"""

from __future__ import annotations

from typing import Any

from core.audit_logger import AuditLogger
from core.db import DatabaseManager
from rules.fsm_gateway import FSMGateway
from tools.base import SessionContext


def get_customer_profile(db: DatabaseManager, fsm: FSMGateway, audit: AuditLogger, customer_id: str, ctx: SessionContext) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T6): 请实现受控客户档案查询工具")


def get_order_detail(db: DatabaseManager, fsm: FSMGateway, audit: AuditLogger, order_id: str, ctx: SessionContext) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T6): 请实现受控订单详情查询工具（含 IDOR 校验与 404 分离）")
