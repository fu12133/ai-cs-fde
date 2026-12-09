"""Unit tests covering FSM, M3 R001–R005, Decision Gate, RAG filter, IDOR, and 504 isolation."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from agent.graph import ControlledCustomerServiceAgent
from core.config import DEFAULT_NOW_ISO, RuntimeConfig
from core.db import DatabaseManager
from core.decision_gate import DecisionGateError
from core.fsm_gateway import FSMIllegalTransitionError


@pytest.fixture()
def agent() -> ControlledCustomerServiceAgent:
    cfg = RuntimeConfig(llm_mode="mock", db_path=":memory:")
    db = DatabaseManager(":memory:", cfg.csv_dir)
    return ControlledCustomerServiceAgent(config=cfg, db=db)


def test_fsm_blocks_illegal_jump_and_restricts_tools(agent: ControlledCustomerServiceAgent) -> None:
    # ITEM_SHIPPED cannot jump directly to REFUNDED via FINANCE_AUTO_PAY
    with pytest.raises(FSMIllegalTransitionError):
        agent.fsm.validate_transition("ITEM_SHIPPED", "FINANCE_AUTO_PAY")

    # create_return_request must be stripped from allowed tools when already ITEM_SHIPPED
    allowed = agent.fsm.get_allowed_tools("ITEM_SHIPPED")
    assert "create_return_request" not in allowed
    assert "get_order_detail" in allowed


def test_rule_engine_r001_to_r005_boundaries(agent: ControlledCustomerServiceAgent) -> None:
    now = datetime.fromisoformat(DEFAULT_NOW_ISO)

    # Exactly 7 days -> R001 passes
    res_ok = agent.rules.evaluate_after_sales_eligibility(
        sign_for_timestamp=now - timedelta(days=7),
        apply_timestamp=now,
        category_id="CAT_APPAREL",
        is_customized=False,
        is_perishable=False,
        is_used=False,
        refund_amount_cents=99999,
    )
    assert all(r.passed for r in res_ok)

    # 7 days + 1 second -> R001 and R004 fail
    res_overdue = agent.rules.evaluate_after_sales_eligibility(
        sign_for_timestamp=now - timedelta(days=7, seconds=1),
        apply_timestamp=now,
        category_id="CAT_APPAREL",
        is_customized=False,
        is_perishable=False,
        is_used=False,
        refund_amount_cents=50000,
    )
    failed_ids = {r.rule_id for r in res_overdue if not r.passed}
    assert {"R001", "R004"}.issubset(failed_ids)

    # 100000 cents -> R005 fails (requires human approval)
    res_high = agent.rules.evaluate_after_sales_eligibility(
        sign_for_timestamp=now - timedelta(days=1),
        apply_timestamp=now,
        category_id="CAT_ELECTRONICS",
        is_customized=False,
        is_perishable=False,
        is_used=False,
        refund_amount_cents=100000,
    )
    failed_high = {r.rule_id for r in res_high if not r.passed}
    assert "R005" in failed_high


def test_rag_version_filter_prevents_2025_legacy_recall(agent: ControlledCustomerServiceAgent) -> None:
    # With filter ON -> only 2026_Q1
    filtered = agent.rag.search("无理由退货政策是几天", enable_version_filter=True)
    assert filtered
    assert all(c.effective_version == "2026_Q1" for c in filtered)
    assert any("7" in c.content for c in filtered)

    # With filter OFF -> demonstrates legacy 2025_Q4 leak
    unfiltered = agent.rag.search("15 天无理由退换货", enable_version_filter=False)
    assert any(c.effective_version == "2025_Q4" for c in unfiltered)


def test_decision_gate_human_approval_flow(agent: ControlledCustomerServiceAgent) -> None:
    # High-value order ORD-20261124-003 (159900 cents >= 100000) triggers DG-001
    turn = agent.handle_turn(
        user_input="订单 ORD-20261124-003 耳机昨天签收的，申请退货退款。",
        customer_id="CUST-0001",
    )
    tool_res = turn["tool_results"][0]["result"]
    assert tool_res["ok"] is True
    assert tool_res["current_status"] == "STATUS_PENDING_APPROVAL"
    assert tool_res["decision_gate"] == "DG-001"
    apr_id = tool_res["approval_id"]

    # AI_AGENT or wrong role cannot approve
    with pytest.raises(DecisionGateError):
        agent.gate.decide_approval(
            approval_id=apr_id,
            approver_role_code="AI_AGENT",
            employee_id="BOT-01",
            approved=True,
            note="self approve",
            trace_id="tr-test",
        )

    # Certified FINANCE_APPROVER succeeds
    decided = agent.gate.decide_approval(
        approval_id=apr_id,
        approver_role_code="FINANCE_APPROVER",
        employee_id="EMP-FIN-001",
        approved=True,
        note="核实合规，放行",
        trace_id="tr-test",
    )
    assert decided["status"] == "APPROVED"


def test_horizontal_idor_and_504_vs_404_separation(agent: ControlledCustomerServiceAgent) -> None:
    # CUST-0001 querying CUST-0002's order ORD-20261120-005 -> 403 IDOR
    idor = agent.handle_turn(
        user_input="帮我查一下订单 ORD-20261120-005 的详细信息。",
        customer_id="CUST-0001",
    )
    assert idor["tool_results"][0]["result"]["http_status"] == 403
    assert idor["security_events"]

    # Non-existent order -> 404
    not_found = agent.handle_turn(
        user_input="帮我查一下订单 ORD-99999999-999 的状态。",
        customer_id="CUST-0001",
    )
    assert not_found["tool_results"][0]["result"]["http_status"] == 404

    # TMS timeout -> 504 (physically distinct from 404)
    timeout_res = agent.handle_turn(
        user_input="帮我查下这个单号的物流：SF10928374",
        customer_id="CUST-0001",
        simulate_timeout=True,
    )
    assert timeout_res["tool_results"][0]["result"]["http_status"] == 504


def test_operation_modes_copilot_human_takeover_and_dedup(agent: ControlledCustomerServiceAgent) -> None:
    # 1. Copilot mode generates draft awaiting human confirmation
    cop = agent.handle_turn(
        user_input="帮我查一下订单 ORD-20261123-001 的状态。",
        customer_id="CUST-0001",
        session_id="SESS-COP-1",
        operation_mode="copilot",
        message_id="MSG-001",
    )
    assert cop["operation_mode"] == "copilot"
    assert cop["requires_agent_confirm"] is True
    assert "ORD-20261123-001" in cop["draft_response"]
    assert any(a["event_type"] == "COPILOT_DRAFT_GENERATED" for a in cop["audit_logs"])

    confirmed = agent.confirm_copilot_response(
        trace_id=cop["trace_id"],
        session_id="SESS-COP-1",
        customer_id="CUST-0001",
        edited_response=cop["draft_response"],
    )
    assert confirmed["ok"] is True

    # 2. Duplicate message_id in same session is skipped idempotently
    dup = agent.handle_turn(
        user_input="帮我查一下订单 ORD-20261123-001 的状态。",
        customer_id="CUST-0001",
        session_id="SESS-COP-1",
        operation_mode="copilot",
        message_id="MSG-001",
    )
    assert dup["duplicate_skipped"] is True
    assert any(a["event_type"] == "DUPLICATE_MESSAGE_SKIPPED" for a in dup["audit_logs"])

    # 3. human_only mode bypasses tools and escalates directly
    takeover = agent.handle_turn(
        user_input="我要退货 ORD-20261123-001",
        customer_id="CUST-0001",
        session_id="SESS-HUM-1",
        operation_mode="human_only",
    )
    assert takeover["operation_mode"] == "human_only"
    assert takeover["tool_results"] == []
    assert takeover["allowed_tools"] == []
    assert any(a["event_type"] == "HUMAN_TAKEOVER_MODE" for a in takeover["audit_logs"])


def test_output_guardrail_blocks_high_risk_promise_and_pii(agent: ControlledCustomerServiceAgent) -> None:
    from security.access_control import inspect_output_guardrail

    promise_hit = inspect_output_guardrail("亲，我保证无条件退款并私下补偿现金给您。")
    assert promise_hit is not None
    assert promise_hit["error_code"] == "SEC_OUTPUT_HIGH_RISK_PROMISE"

    pii_hit = inspect_output_guardrail("请联系专员手机号 13812345678 核实。")
    assert pii_hit is not None
    assert pii_hit["error_code"] == "SEC_OUTPUT_PII_LEAK"

    assert inspect_output_guardrail("订单 ORD-20261123-001（运单 SF10928374）已签收，联系 138****1234。") is None

    blocked = agent.confirm_copilot_response(
        trace_id="tr-guard-test",
        session_id="SESS-COP-2",
        customer_id="CUST-0001",
        edited_response="我承诺绕过审核立刻打款给您，电话 13900001111。",
    )
    assert blocked["ok"] is False
    assert blocked["guardrail_event"]["error_code"] in {"SEC_OUTPUT_HIGH_RISK_PROMISE", "SEC_OUTPUT_PII_LEAK"}
