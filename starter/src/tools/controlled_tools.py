"""Facade delegating all 8 controlled tools to single-responsibility modules."""

from __future__ import annotations

from typing import Any

from core.audit_logger import AuditLogger
from core.config import RuntimeConfig
from core.db import DatabaseManager
from core.decision_gate import DecisionGateManager
from rag.retriever import PolicyKnowledgeRetriever
from rules.fsm_gateway import FSMGateway
from rules.rule_engine import RuleEngine
from tools import handoff_tool, knowledge_tool, logistics_tool, order_tool, return_tool
from tools.base import SessionContext


class ControlledToolkit:
    """Facade providing unified access to the 8 specification-compliant controlled tools."""

    def __init__(
        self,
        *,
        db: DatabaseManager,
        fsm: FSMGateway,
        rules: RuleEngine,
        gate: DecisionGateManager,
        rag: PolicyKnowledgeRetriever,
        audit: AuditLogger,
        config: RuntimeConfig,
    ) -> None:
        self.db = db
        self.fsm = fsm
        self.rules = rules
        self.gate = gate
        self.rag = rag
        self.audit = audit
        self.config = config

    def get_customer_profile(self, customer_id: str, ctx: SessionContext) -> dict[str, Any]:
        return order_tool.get_customer_profile(self.db, self.fsm, self.audit, customer_id, ctx)

    def get_order_detail(self, order_id: str, ctx: SessionContext) -> dict[str, Any]:
        return order_tool.get_order_detail(self.db, self.fsm, self.audit, order_id, ctx)

    def get_logistics_tracking(self, order_or_tracking_id: str, ctx: SessionContext) -> dict[str, Any]:
        return logistics_tool.get_logistics_tracking(self.db, self.fsm, self.audit, order_or_tracking_id, ctx)

    def search_product_info(self, query: str, ctx: SessionContext) -> dict[str, Any]:
        return knowledge_tool.search_product_info(self.rag, self.fsm, self.audit, query, ctx)

    def search_service_policy(self, query: str, ctx: SessionContext) -> dict[str, Any]:
        return knowledge_tool.search_service_policy(self.rag, self.fsm, self.audit, query, ctx)

    def create_return_request(self, order_id: str, reason: str, ctx: SessionContext) -> dict[str, Any]:
        return return_tool.create_return_request(self.db, self.fsm, self.rules, self.gate, self.audit, self.config, order_id, reason, ctx)

    def create_customer_ticket(self, customer_id: str, issue: str, ctx: SessionContext, *, order_id: str | None = None, reason_code: str = "GENERAL_FOLLOW_UP") -> dict[str, Any]:
        return handoff_tool.create_customer_ticket(self.db, self.fsm, self.audit, self.config, customer_id, issue, ctx, order_id=order_id, reason_code=reason_code)

    def transfer_to_human(self, session_id: str, reason_code: str, summary: str, ctx: SessionContext) -> dict[str, Any]:
        return handoff_tool.transfer_to_human(self.db, self.fsm, self.audit, self.config, session_id, reason_code, summary, ctx)
