"""Shared session context and FSM guard helpers for controlled tools."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.audit_logger import AuditLogger
from rules.fsm_gateway import FSMGateway


@dataclass
class SessionContext:
    session_id: str
    customer_id: str
    trace_id: str
    role_code: str = "AI_AGENT"
    simulate_timeout: bool = False
    enable_rag_version_filter: bool = True
    current_as_status: str | None = None
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    security_events: list[dict[str, Any]] = field(default_factory=list)


def record_tool(ctx: SessionContext, tool_name: str, args: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    ctx.tool_calls.append({"tool_name": tool_name, "args": args, "result": result})
    return result


def ensure_fsm_tool_allowed(fsm: FSMGateway, audit: AuditLogger, ctx: SessionContext, tool_name: str) -> dict[str, Any] | None:
    if not fsm.is_tool_allowed(ctx.current_as_status, tool_name):
        err = {
            "ok": False,
            "http_status": 403,
            "error_code": "FSM_TOOL_BLOCKED",
            "message": f"FSM网关阻断：当前售后状态 '{ctx.current_as_status}' 禁止调用工具 '{tool_name}'",
        }
        ctx.security_events.append(err)
        audit.log_event(
            trace_id=ctx.trace_id, session_id=ctx.session_id, actor_role=ctx.role_code,
            event_type="FSM_GUARD_BLOCKED", tool_name=tool_name, customer_id=ctx.customer_id,
            outcome="BLOCKED", details=err,
        )
        return err
    return None
