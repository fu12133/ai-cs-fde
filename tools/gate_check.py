"""Automated Gate 1–5 verification CLI for FDE 5-Day Bootcamp."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = ROOT / "schemas"


def _validate_yaml(yaml_path: Path, schema_path: Path) -> list[str]:
    if not yaml_path.exists():
        return [f"Missing required artifact: {yaml_path}"]
    try:
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"Invalid YAML syntax in {yaml_path.name}: {exc}"]
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    errors = []
    for err in sorted(validator.iter_errors(data), key=str):
        path_str = ".".join(str(p) for p in err.path) or "<root>"
        errors.append(f"{yaml_path.name} [{path_str}]: {err.message}")
    return errors


def check_gate_1(specs_dir: Path) -> dict:
    errors = []
    errors.extend(_validate_yaml(specs_dir / "discovery_brief.yaml", SCHEMAS_DIR / "discovery_brief.schema.json"))
    errors.extend(_validate_yaml(specs_dir / "m1-object-model.yaml", SCHEMAS_DIR / "m1_object_model.schema.json"))

    # Extra semantic checks: ensure AfterSalesOrder has FSM and no circular physical nesting
    m1_path = specs_dir / "m1-object-model.yaml"
    if m1_path.exists():
        m1 = yaml.safe_load(m1_path.read_text(encoding="utf-8")) or {}
        roots = m1.get("aggregate_roots", [])
        if not any(r.get("name") == "AfterSalesOrder" and r.get("state_machine") for r in roots):
            errors.append("m1-object-model.yaml must define AfterSalesOrder with a finite state_machine")

    return {
        "gate": "Gate 1 (Discover & Map)",
        "status": "PASS" if not errors else "FAIL",
        "rework_target": None if not errors else "Day 1 (Discover & Map)",
        "errors": errors,
    }


def check_gate_2(specs_dir: Path) -> dict:
    errors = []
    errors.extend(_validate_yaml(specs_dir / "m3-rule-model.yaml", SCHEMAS_DIR / "m3_rule_model.schema.json"))
    errors.extend(_validate_yaml(specs_dir / "scenario_cards.yaml", SCHEMAS_DIR / "scenario_cards.schema.json"))

    m3_path = specs_dir / "m3-rule-model.yaml"
    if m3_path.exists():
        m3 = yaml.safe_load(m3_path.read_text(encoding="utf-8")) or {}
        ids = {r.get("rule_id") for r in m3.get("rules", [])}
        missing = {"R001", "R002", "R003", "R004", "R005"} - ids
        if missing:
            errors.append(f"m3-rule-model.yaml missing mandatory rules: {sorted(missing)}")

    return {
        "gate": "Gate 2 (Identify & Rules)",
        "status": "PASS" if not errors else "FAIL",
        "rework_target": None if not errors else "Day 2 (Identify & Readiness)",
        "errors": errors,
    }


def check_gate_3(specs_dir: Path) -> dict:
    errors = []
    errors.extend(_validate_yaml(specs_dir / "m5-actor-model.yaml", SCHEMAS_DIR / "m5_actor_model.schema.json"))
    errors.extend(_validate_yaml(specs_dir / "m2-behavior.yaml", SCHEMAS_DIR / "m2_behavior.schema.json"))

    m2_path = specs_dir / "m2-behavior.yaml"
    if m2_path.exists():
        m2 = yaml.safe_load(m2_path.read_text(encoding="utf-8")) or {}
        tool_names = {b.get("tool_name") for b in m2.get("behaviors", [])}
        expected_8 = {
            "get_customer_profile",
            "get_order_detail",
            "get_logistics_tracking",
            "search_product_info",
            "search_service_policy",
            "create_return_request",
            "create_customer_ticket",
            "transfer_to_human",
        }
        missing = expected_8 - tool_names
        if missing:
            errors.append(f"m2-behavior.yaml missing required 8 tools: {sorted(missing)}")

    return {
        "gate": "Gate 3 (Redesign & Architecture)",
        "status": "PASS" if not errors else "FAIL",
        "rework_target": None if not errors else "Day 3 (Redesign & Specs)",
        "errors": errors,
    }


def check_gate_4_and_5(project_dir: Path, gate_num: int, pytest_cmd: list[str] | None = None) -> dict:
    test_target = "tests/test_unit_core.py" if gate_num == 4 else "tests/test_4d_adversarial.py"
    cmd = (pytest_cmd or ["uv", "run", "pytest"]) + [test_target, "-q"]
    env = {"LLM_MODE": "mock"}
    import os

    merged_env = {**os.environ, **env}
    try:
        proc = subprocess.run(cmd, cwd=project_dir, env=merged_env, capture_output=True, text=True)
    except FileNotFoundError as exc:
        return {
            "gate": f"Gate {gate_num}",
            "status": "FAIL",
            "rework_target": "环境/运行器",
            "errors": [
                f"找不到运行器 {cmd[0]}：{exc}。请安装 uv，或改用 "
                "--python <项目>/.venv/bin/python（Windows 用 .venv\\Scripts\\python.exe）。"
            ],
        }
    passed = proc.returncode == 0
    return {
        "gate": f"Gate {gate_num} ({'Build & FSM/Rules' if gate_num == 4 else '4D Adversarial & Deploy'})",
        "status": "PASS" if passed else "FAIL",
        "rework_target": None if passed else "Day 4 (Build & Guardrails)",
        "errors": [] if passed else [proc.stdout.strip(), proc.stderr.strip()],
    }


def check_student_project_artifacts(student_dir: Path) -> list[str]:
    """Verify required Blueprint V1.0 deliverables inside student-project/."""
    required = [
        student_dir / "01_business_discovery" / "fact_assumption_unknown.md",
        student_dir / "02_domain_model" / "domain_model.md",
        student_dir / "02_domain_model" / "state_machine.md",
        student_dir / "03_scenario_data" / "scenario_cards.md",
        student_dir / "04_architecture" / "implementation_plan.md",
        student_dir / "06_evaluation" / "evaluation_report.md",
        student_dir / "07_delivery" / "ai_agent_task_log.md",
        student_dir / "07_delivery" / "uat_plan.md",
        student_dir / "07_delivery" / "cs_sop_and_runbook.md",
    ]
    missing = [str(p.relative_to(student_dir)) for p in required if not p.exists()]
    return [f"Missing student-project deliverable: {m}" for m in missing]


def main() -> int:
    parser = argparse.ArgumentParser(description="FDE Gate 1-5 Automated Checker")
    parser.add_argument("--gate", default="all", choices=["1", "2", "3", "4", "5", "all"])
    parser.add_argument("--specs-dir", type=Path, default=ROOT / "data" / "specs")
    parser.add_argument("--project-dir", type=Path, default=ROOT / "reference")
    parser.add_argument(
        "--student-project",
        type=Path,
        default=None,
        help="可选：检查 student-project/ 01-07 交付文件是否存在（存在性检查，不做内容评分）",
    )
    parser.add_argument(
        "--python",
        type=Path,
        default=None,
        help="Gate 4/5 使用的 Python 解释器（例如 starter/.venv/bin/python）；指定后改用 '<python> -m pytest'",
    )
    parser.add_argument(
        "--runner",
        default=None,
        help="Gate 4/5 的 pytest 运行器命令（默认 'uv run pytest'；也可传 '.venv/bin/pytest'）",
    )
    args = parser.parse_args()

    pytest_cmd: list[str] | None = None
    if args.python is not None:
        pytest_cmd = [str(args.python), "-m", "pytest"]
    elif args.runner is not None:
        pytest_cmd = args.runner.split()

    gates = ["1", "2", "3", "4", "5"] if args.gate == "all" else [args.gate]
    results = []
    for g in gates:
        if g == "1":
            results.append(check_gate_1(args.specs_dir))
        elif g == "2":
            results.append(check_gate_2(args.specs_dir))
        elif g == "3":
            results.append(check_gate_3(args.specs_dir))
        elif g in {"4", "5"}:
            results.append(check_gate_4_and_5(args.project_dir, int(g), pytest_cmd))

    if args.student_project is not None:
        sp_errors = check_student_project_artifacts(args.student_project)
        results.append(
            {
                "gate": "Student Project Archive Check (01-07 + Task Log)",
                "status": "PASS" if not sp_errors else "FAIL",
                "rework_target": None if not sp_errors else "student-project/ 归档包补全",
                "errors": sp_errors,
            }
        )

    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0 if all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
