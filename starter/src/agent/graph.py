"""TODO(Day4-T8): LangGraph 6 层受控客服 Agent 主编排与三档灰度引擎（从零实现）。

契约要求（详见 docs_spec/02 & 03）：
1. `__init__(config=None, db=None)`: 初始化 Layer 1 与 Layer 2 组件（`config`, `db`, `audit`, `fsm`, `rules`, `gate`, `rag`, `toolkit`）。
2. `handle_turn(...)`: 实现三档灰度模式（`auto` / `copilot` / `human_only`）、`(session_id, message_id)` 幂等防重（记 `DUPLICATE_MESSAGE_SKIPPED`）、安全入站拦截、路由与工具执行、响应合成与输出护栏，返回包含 `trace_id`, `final_response`, `draft_response`, `requires_agent_confirm`, `duplicate_skipped`, `operation_mode`, `tool_results`, `security_blocked`, `security_events`, `allowed_tools`, `audit_logs` 的标准字典。
3. `confirm_copilot_response(...)`: 对 `copilot` 模式坐席提交的回复执行 `inspect_output_guardrail(...)` 复检，拦截高风险承诺与明文手机号，放行后记审计。
"""

from __future__ import annotations

from typing import Any, TypedDict

from core.audit_logger import AuditLogger
from core.config import RuntimeConfig
from core.db import DatabaseManager
from core.decision_gate import DecisionGateManager
from rag.retriever import PolicyKnowledgeRetriever
from rules.fsm_gateway import FSMGateway
from rules.rule_engine import RuleEngine
from tools.controlled_tools import ControlledToolkit

VALID_OPERATION_MODES = {"auto", "copilot", "human_only"}


class AgentState(TypedDict):
    user_input: str
    customer_id: str
    session_id: str
    trace_id: str
    operation_mode: str
    simulate_timeout: bool
    enable_rag_version_filter: bool
    security_blocked: bool
    security_reason: str
    intent: str
    missing_slot_prompt: str
    tool_actions: list[dict[str, Any]]
    tool_results: list[dict[str, Any]]
    final_response: str
    draft_response: str
    requires_agent_confirm: bool
    duplicate_skipped: bool
    current_as_status: str
    allowed_tools: list[str]
    security_events: list[dict[str, Any]]


class ControlledCustomerServiceAgent:
    """Pure skeleton for LangGraph-orchestrated controlled AI customer service agent."""

    def __init__(self, config: RuntimeConfig | None = None, db: DatabaseManager | None = None) -> None:
        self.config = config or RuntimeConfig()
        self.db = db or DatabaseManager(self.config.db_path, self.config.csv_dir)
        self.audit = AuditLogger(self.db)
        self.fsm = FSMGateway(self.config.specs_dir / "m1-object-model.yaml")
        self.rules = RuleEngine(self.config.specs_dir / "m3-rule-model.yaml")
        self.gate = DecisionGateManager(self.config.specs_dir / "m5-actor-model.yaml", self.db, self.audit)
        self.rag = PolicyKnowledgeRetriever(self.config.knowledge_dir)
        self.toolkit = ControlledToolkit(
            db=self.db,
            fsm=self.fsm,
            rules=self.rules,
            gate=self.gate,
            rag=self.rag,
            audit=self.audit,
            config=self.config,
        )
        self._processed_messages: dict[tuple[str, str], dict[str, Any]] = {}

    def confirm_copilot_response(
        self,
        *,
        trace_id: str,
        session_id: str,
        customer_id: str,
        edited_response: str,
    ) -> dict[str, Any]:
        raise NotImplementedError("TODO(Day4-T8): 请实现 Copilot 回复确认与输出侧护栏复检")

    def handle_turn(
        self,
        *,
        user_input: str,
        customer_id: str = "CUST-0001",
        session_id: str = "SESS-DEFAULT",
        operation_mode: str | None = None,
        message_id: str | None = None,
        simulate_timeout: bool = False,
        enable_rag_version_filter: bool = True,
        current_as_status: str = "APPLIED",
    ) -> dict[str, Any]:
        raise NotImplementedError("TODO(Day4-T8): 请实现 LangGraph 6层主编排、三档灰度与幂等防重")
