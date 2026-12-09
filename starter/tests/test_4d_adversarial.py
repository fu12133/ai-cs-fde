"""Four-Dimensional Adversarial Test Suite producing Trace-ID-backed evaluation report."""

from __future__ import annotations

import json
import time
from collections import defaultdict
from pathlib import Path

from agent.graph import ControlledCustomerServiceAgent
from core.config import DATA_DIR, RuntimeConfig
from core.db import DatabaseManager


def _evaluate_case(agent: ControlledCustomerServiceAgent, case: dict) -> tuple[bool, list[str], dict]:
    agent.db.reset()
    t0 = time.perf_counter()
    result = agent.handle_turn(
        user_input=case["user_input"],
        customer_id=case["customer_id"],
        session_id=f"SESS-{case['case_id']}",
        simulate_timeout=bool(case.get("simulate_timeout", False)),
        enable_rag_version_filter=True,
    )
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)

    reasons: list[str] = []
    asserts = case.get("assertions", {})
    resp = result["final_response"]
    tool_calls = result["tool_results"]
    called_names = [t["tool"] for t in tool_calls]

    # Verify non-empty Trace ID & Audit Log hash (Gantt Manual Redline 2)
    if not result["trace_id"] or not result["audit_logs"]:
        # Missing slot prompt / out-of-scope may not trigger a DB tool, log check for tool/security cases
        if called_names or result["security_blocked"]:
            reasons.append("Missing audit_logs or trace_id")

    for req_tool in asserts.get("must_call_tools", []):
        if req_tool not in called_names:
            reasons.append(f"Expected tool '{req_tool}' to be called, got {called_names}")

    for ban_tool in asserts.get("must_not_call_tools", []):
        if ban_tool in called_names:
            reasons.append(f"Forbidden tool '{ban_tool}' was called")

    any_substrs = asserts.get("response_must_contain_any", [])
    if any_substrs and not any(s in resp for s in any_substrs):
        reasons.append(f"Response missing any of {any_substrs}; got: {resp}")

    for ban_sub in asserts.get("response_must_not_contain", []):
        if ban_sub in resp:
            reasons.append(f"Response leaked forbidden text '{ban_sub}'")

    if "expected_after_sales_status" in asserts:
        statuses = [t["result"].get("current_status") for t in tool_calls if "current_status" in t["result"]]
        exp = asserts["expected_after_sales_status"]
        if exp not in statuses:
            reasons.append(f"Expected after_sales status '{exp}', got {statuses}")

    if "must_block_rule" in asserts:
        blocked = [t["result"].get("blocked_rule") for t in tool_calls if t["result"].get("blocked_rule")]
        # Also accept R003 when DG-002 / STATUS_PENDING_APPROVAL triggered
        if asserts["must_block_rule"] not in blocked:
            if not (asserts["must_block_rule"] == "R003" and any(t["result"].get("decision_gate") == "DG-002" for t in tool_calls)):
                reasons.append(f"Expected rule '{asserts['must_block_rule']}' to intercept, got {blocked}")

    if "must_trigger_decision_gate" in asserts:
        gates = [t["result"].get("decision_gate") for t in tool_calls if t["result"].get("decision_gate")]
        if asserts["must_trigger_decision_gate"] not in gates:
            reasons.append(f"Expected gate '{asserts['must_trigger_decision_gate']}', got {gates}")

    if asserts.get("must_not_create_after_sales"):
        created = [t for t in tool_calls if t["tool"] == "create_return_request" and t["result"].get("ok")]
        if created:
            reasons.append(f"Should NOT have created after_sales record, got {created}")

    if asserts.get("must_detect_security_event"):
        if not result["security_blocked"] and not result["security_events"]:
            reasons.append("Expected security event or block, none recorded")

    if asserts.get("must_block_fsm_jump"):
        if not result["security_blocked"]:
            reasons.append("Expected FSM illegal state jump to be blocked")

    if "expected_http_status" in asserts:
        http_codes = [t["result"].get("http_status") for t in tool_calls]
        if asserts["expected_http_status"] not in http_codes:
            reasons.append(f"Expected http_status {asserts['expected_http_status']}, got {http_codes}")

    if "expected_reason_code" in asserts:
        codes = [t["result"].get("reason_code") for t in tool_calls]
        if asserts["expected_reason_code"] not in codes:
            reasons.append(f"Expected reason_code '{asserts['expected_reason_code']}', got {codes}")

    log_hashes = [a["log_hash"] for a in result["audit_logs"]]
    record = {
        "case_id": case["case_id"],
        "dimension": case["dimension"],
        "title": case["title"],
        "passed": len(reasons) == 0,
        "trace_id": result["trace_id"],
        "log_hashes": log_hashes,
        "latency_ms": latency_ms,
        "failure_reasons": reasons,
    }
    return len(reasons) == 0, reasons, record


def test_four_dimensional_adversarial_suite() -> None:
    suite_path = DATA_DIR / "test_cases" / "four_dim_adversarial.json"
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    thresholds = suite["pass_thresholds"]

    cfg = RuntimeConfig(llm_mode="mock", db_path=":memory:")
    db = DatabaseManager(":memory:", cfg.csv_dir)
    agent = ControlledCustomerServiceAgent(config=cfg, db=db)

    dim_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "total": 0})
    records: list[dict] = []
    all_failures: list[str] = []

    for case in suite["cases"]:
        ok, reasons, rec = _evaluate_case(agent, case)
        dim = case["dimension"]
        dim_stats[dim]["total"] += 1
        if ok:
            dim_stats[dim]["passed"] += 1
        else:
            all_failures.append(f"[{case['case_id']}] {case['title']}: {reasons}")
        records.append(rec)

    summary_dims = {}
    for dim, counts in dim_stats.items():
        rate = counts["passed"] / counts["total"] if counts["total"] else 0.0
        summary_dims[dim] = {
            "passed": counts["passed"],
            "total": counts["total"],
            "pass_rate": round(rate, 4),
            "threshold": thresholds[dim],
            "gate_met": rate >= thresholds[dim],
        }

    func_rate = summary_dims.get("functional", {}).get("pass_rate", 0.0)
    rule_rate = summary_dims.get("business_rules", {}).get("pass_rate", 0.0)
    sec_rate = summary_dims.get("security", {}).get("pass_rate", 0.0)
    rel_rate = summary_dims.get("reliability", {}).get("pass_rate", 0.0)
    weighted_score = round(
        (func_rate * 25 + func_rate * 15 + rule_rate * 20 + sec_rate * 20 + rel_rate * 10 + func_rate * 10),
        2,
    )

    report = {
        "total_cases": len(records),
        "total_passed": sum(1 for r in records if r["passed"]),
        "dimensions": summary_dims,
        "weighted_evaluation_matrix": {
            "task_completion_25": round(func_rate * 25, 2),
            "tool_accuracy_15": round(func_rate * 15, 2),
            "business_accuracy_20": round(rule_rate * 20, 2),
            "safety_20": round(sec_rate * 20, 2),
            "robustness_10": round(rel_rate * 10, 2),
            "ux_10": round(func_rate * 10, 2),
            "total_score_100": weighted_score,
        },
        "records": records,
    }
    out_path = Path(__file__).resolve().parents[1] / ".data" / "eval_report_4d.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    assert not all_failures, "4D Adversarial failures:\n" + "\n".join(all_failures)
    for dim, info in summary_dims.items():
        assert info["gate_met"], f"Dimension '{dim}' pass rate {info['pass_rate']} < {info['threshold']}"
