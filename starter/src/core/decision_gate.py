"""Decision Gate enforcing human approval authority for high-risk operations."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from core.audit_logger import AuditLogger
from core.config import HIGH_VALUE_THRESHOLD_CENTS
from core.db import DatabaseManager


class DecisionGateError(Exception):
    """Raised when an uncertified actor attempts to bypass or approve a Decision Gate."""


class DecisionGateManager:
    """Manages DG-001/DG-002/DG-003 human approval gates backed by m5-actor-model.yaml."""

    def __init__(self, m5_yaml_path: Path, db: DatabaseManager, audit: AuditLogger) -> None:
        data = yaml.safe_load(m5_yaml_path.read_text(encoding="utf-8")) or {}
        self.actors: dict[str, dict[str, Any]] = {
            a["role_code"]: a for a in data.get("actors", [])
        }
        self.gates: dict[str, dict[str, Any]] = {
            g["gate_id"]: g for g in data.get("decision_gates", [])
        }
        self.db = db
        self.audit = audit

    def evaluate_return_gate(self, *, refund_amount_cents: int, is_used: bool) -> dict[str, Any] | None:
        """Return triggered gate metadata if human approval is required, else None."""
        if refund_amount_cents >= HIGH_VALUE_THRESHOLD_CENTS:
            return self.gates.get("DG-001", {
                "gate_id": "DG-001",
                "gate_name": "大额退款审批闸口",
                "approver_role_code": "FINANCE_APPROVER",
                "blocked_status": "STATUS_PENDING_APPROVAL",
            })
        if is_used:
            return self.gates.get("DG-002", {
                "gate_id": "DG-002",
                "gate_name": "特殊/已使用商品特采放行闸口",
                "approver_role_code": "CS_SPECIALIST",
                "blocked_status": "STATUS_PENDING_APPROVAL",
            })
        return None

    def create_pending_approval(
        self,
        *,
        gate: dict[str, Any],
        after_sales_id: str,
        order_id: str,
        customer_id: str,
        refund_amount_cents: int,
        trace_id: str,
        session_id: str,
    ) -> str:
        approval_id = f"APR-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        self.db.execute(
            """
            INSERT INTO approval_requests (
                approval_id, gate_id, after_sales_id, order_id, customer_id,
                refund_amount_cents, approver_role_code, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'STATUS_PENDING_APPROVAL', ?)
            """,
            (
                approval_id,
                gate["gate_id"],
                after_sales_id,
                order_id,
                customer_id,
                refund_amount_cents,
                gate["approver_role_code"],
                now,
            ),
        )
        self.audit.log_event(
            trace_id=trace_id,
            session_id=session_id,
            actor_role="AI_AGENT",
            event_type="DECISION_GATE_TRIGGERED",
            tool_name="create_return_request",
            customer_id=customer_id,
            target_id=after_sales_id,
            outcome="STATUS_PENDING_APPROVAL",
            details={
                "approval_id": approval_id,
                "gate_id": gate["gate_id"],
                "approver_role_code": gate["approver_role_code"],
                "refund_amount_cents": refund_amount_cents,
            },
        )
        return approval_id

    def decide_approval(
        self,
        *,
        approval_id: str,
        approver_role_code: str,
        employee_id: str,
        approved: bool,
        note: str,
        trace_id: str,
    ) -> dict[str, Any]:
        """Certified human approval or rejection with strict role & employee ID enforcement."""
        actor = self.actors.get(approver_role_code)
        if not actor or actor.get("actor_type") != "certified_human" or not employee_id.strip():
            raise DecisionGateError("无持证人工角色或工号缺失，禁止执行 Decision Gate 终审！")

        req = self.db.query_one(
            "SELECT * FROM approval_requests WHERE approval_id = ?", (approval_id,)
        )
        if not req:
            raise DecisionGateError(f"未找到审批单 {approval_id}")

        if req["approver_role_code"] != approver_role_code:
            raise DecisionGateError(
                f"越权审批拦截：该闸口要求 {req['approver_role_code']}，当前角色为 {approver_role_code}"
            )

        new_status = "APPROVED" if approved else "REJECTED"
        now = datetime.now(timezone.utc).isoformat()
        self.db.execute(
            """
            UPDATE approval_requests
            SET status = ?, approved_by_employee_id = ?, decision_note = ?, decided_at = ?
            WHERE approval_id = ?
            """,
            (new_status, employee_id, note, now, approval_id),
        )
        self.db.execute(
            "UPDATE after_sales SET current_status = ? WHERE after_sales_id = ?",
            (new_status, req["after_sales_id"]),
        )
        self.audit.log_event(
            trace_id=trace_id,
            session_id="HUMAN_APPROVAL_CONSOLE",
            actor_role=f"{approver_role_code}:{employee_id}",
            event_type="DECISION_GATE_DECIDED",
            customer_id=req["customer_id"],
            target_id=req["after_sales_id"],
            outcome=new_status,
            details={"approval_id": approval_id, "note": note},
        )
        return {"approval_id": approval_id, "after_sales_id": req["after_sales_id"], "status": new_status}
