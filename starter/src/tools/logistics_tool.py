"""TODO(Day4-T6): 实时物流追踪受控工具（从零实现）。

契约要求：
- 调用前校验 `ensure_fsm_tool_allowed`；
- 按 `order_id` 或 `tracking_number` 查询，不存在返回 `http_status=404`；
- 必须调用 `verify_ownership` 防横向越权；
- `ctx.simulate_timeout` 或数据库 `simulate_timeout == 'true'` 时返回 `http_status=504`（严禁混为 404）。
"""

from __future__ import annotations

from typing import Any

from core.audit_logger import AuditLogger
from core.db import DatabaseManager
from rules.fsm_gateway import FSMGateway
from tools.base import SessionContext


def get_logistics_tracking(
    db: DatabaseManager,
    fsm: FSMGateway,
    audit: AuditLogger,
    order_or_tracking_id: str,
    ctx: SessionContext,
) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T6): 请实现受控物流追踪工具（含 IDOR 与 504/404 物理隔离）")
