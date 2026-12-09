#!/usr/bin/env python3
"""Day 3（架构 ADR + T1–T8 开发计划 + 第 2 层通用底座 T1–T4）分步与全量自动化验收体检。

用法：
  .venv/bin/python tools/check_day3_deliverables.py --project-dir . --step smoke|arch|plan|t1|t2|t3|t4|all
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    import jsonschema
    import yaml
except ImportError:
    print("ERROR: 缺少 yaml 或 jsonschema 依赖，请使用项目 .venv/bin/python 运行", file=sys.stderr)
    raise SystemExit(1)

EXPECTED_8_TOOLS = {
    "get_customer_profile",
    "get_order_detail",
    "get_logistics_tracking",
    "search_product_info",
    "search_service_policy",
    "create_return_request",
    "create_customer_ticket",
    "transfer_to_human",
}

FORBIDDEN_TEST_HARDCODED_IDS = ("ORD-20261123-001", "CUST-0001")


def _check_nonempty_files(root: Path, rel_paths: list[str]) -> list[str]:
    errs: list[str] = []
    for rel in rel_paths:
        p = root / rel
        if not p.is_file():
            errs.append(f"缺失文件: {rel}")
        else:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if not txt.strip():
                errs.append(f"文件为空: {rel}")
            elif "[填写" in txt or "# TODO(" in txt:
                errs.append(f"文件尚未填写完成（含未替换占位符 [填写...] / # TODO(...)）：{rel}")
    return errs


def _run_pytest(starter_dir: Path, args: list[str]) -> tuple[bool, str]:
    env = {**os.environ, "LLM_MODE": "mock"}
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *args],
        cwd=starter_dir,
        env=env,
        capture_output=True,
        text=True,
    )
    out = (proc.stdout + "\n" + proc.stderr).strip()
    summary_line = [ln for ln in out.splitlines() if "passed" in ln or "failed" in ln or "ERROR" in ln]
    tail = summary_line[-1] if summary_line else (out.splitlines()[-1] if out else f"rc={proc.returncode}")
    return proc.returncode == 0, tail


def _validate_yaml(root: Path, yaml_rel: str, schema_rel: str) -> tuple[dict | None, list[str]]:
    yp = root / yaml_rel
    sp = root / schema_rel
    if not yp.is_file():
        return None, [f"缺失 YAML: {yaml_rel}"]
    if not sp.is_file():
        return None, [f"缺失 Schema: {schema_rel}"]
    try:
        data = yaml.safe_load(yp.read_text(encoding="utf-8"))
    except Exception as exc:
        return None, [f"YAML 解析失败 ({yaml_rel}): {exc}"]
    schema = json.loads(sp.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    errs = []
    for err in sorted(validator.iter_errors(data), key=str):
        path_str = ".".join(str(p) for p in err.path) or "<root>"
        errs.append(f"{yaml_rel} [{path_str}]: {err.message}")
    return data if isinstance(data, dict) else None, errs


def _check_anti_cheat_tests(starter_dir: Path) -> list[str]:
    tf = starter_dir / "tests" / "test_tech_foundation.py"
    if not tf.is_file():
        return ["缺失 starter/tests/test_tech_foundation.py"]
    txt = tf.read_text(encoding="utf-8", errors="ignore")
    required_anchors = (
        "def test_t1_prompts_and_tool_schemas",
        "def test_t2_rag_version_filter_and_prefix_isolation",
        "def test_t3_fsm_gateway_and_rule_engine",
        "def test_t4_security_access_control",
        "100000",
        "2025_Q4",
        "SEC_HORIZONTAL_IDOR",
        "138****1234",
    )
    missing = [a for a in required_anchors if a not in txt]
    if missing:
        return [f"疑似修改/弱化 test_tech_foundation.py，缺少核心断言锚点: {', '.join(missing)}"]
    return []


def check_smoke(root: Path) -> tuple[bool, str]:
    starter_dir = root / "starter"
    if not starter_dir.is_dir():
        return False, "缺失 starter/ 目录（请先完成 Step 0 装入）"
    errs = _check_nonempty_files(
        root,
        [
            "data/specs/discovery_brief.yaml",
            "data/specs/scenario_cards.yaml",
            "data/specs/m5-actor-model.yaml",
            "data/specs/m1-object-model.yaml",
            "data/specs/m2-behavior.yaml",
            "data/specs/m3-rule-model.yaml",
            "starter/tests/test_framework_smoke.py",
            "starter/tests/test_tech_foundation.py",
        ],
    )
    if errs:
        return False, " | ".join(errs)
    ok, msg = _run_pytest(starter_dir, ["tests/test_framework_smoke.py", "-q"])
    if not ok:
        return False, f"test_framework_smoke 失败: {msg}"
    return True, f"starter/ 骨架与 6 份 data/specs 就位；{msg}"


def check_arch(root: Path) -> tuple[bool, str]:
    req_docs = [
        "student-project/04_architecture/architecture.md",
        "student-project/04_architecture/tech_selection_adr.md",
        "student-project/04_architecture/prompt_and_context_design.md",
        "student-project/04_architecture/workflow.md",
        "student-project/04_architecture/tool_specs.md",
    ]
    errs = _check_nonempty_files(root, req_docs)
    combined = "\n".join(
        (root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in req_docs
        if (root / rel).is_file()
    )
    if combined:
        for kw in ("LangGraph", "504", "403", "DG-001", "RAG"):
            if kw not in combined:
                errs.append(f"04_architecture 架构/ADR 文档缺少关键架构元素: {kw}")
        if not any(k in combined for k in ("Streamlit", "前端", "CLI")):
            errs.append("04_architecture 缺少软件工程前端与交互层选型说明（如 Streamlit/CLI/前端）")
        if not any(k in combined for k in ("SQLite", "存储", "PostgreSQL")):
            errs.append("04_architecture 缺少软件工程数据与存储层选型说明（如 SQLite/PostgreSQL/存储）")
        if not any(k in combined for k in ("408", "To-Be", "As-Is")):
            errs.append("04_architecture/workflow.md 缺少与 Day 1 As-Is（408s）的 To-Be 流程对比")

    _, m5_errs = _validate_yaml(root, "student-project/specs/m5-actor-model.yaml", "schemas/m5_actor_model.schema.json")
    errs.extend(m5_errs)
    m2_data, m2_errs = _validate_yaml(root, "student-project/specs/m2-behavior.yaml", "schemas/m2_behavior.schema.json")
    errs.extend(m2_errs)
    if isinstance(m2_data, dict):
        tools = {b.get("tool_name") for b in (m2_data.get("behaviors") or []) if isinstance(b, dict)}
        missing_tools = EXPECTED_8_TOOLS - tools
        if missing_tools:
            errs.append(f"m2-behavior.yaml 缺少标准受控工具: {sorted(missing_tools)}")

    if errs:
        return False, " | ".join(errs)
    return True, "4 份架构/ADR 文档齐备 6 层控面、三链路与 LangGraph 选型，且 Gate 3 YAML 契约校验通过"


def check_plan(root: Path) -> tuple[bool, str]:
    rel = "student-project/04_architecture/implementation_plan.md"
    errs = _check_nonempty_files(root, [rel])
    fp = root / rel
    if fp.is_file():
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        missing_t = [f"T{i}" for i in range(1, 9) if f"T{i}" not in txt]
        if missing_t:
            errs.append(f"{rel} 缺少任务拆解条目: {', '.join(missing_t)}")
        if "test_tech_foundation" not in txt:
            errs.append(f"{rel} 缺少 Day 3 对应测试基准 (test_tech_foundation)")
    if errs:
        return False, " | ".join(errs)
    return True, "implementation_plan.md 已按 T1–T8 正交拆解并映射对应机器验收测试"


def check_task(root: Path, *, task_key: str, test_filter: str, target_files: list[str], label: str) -> tuple[bool, str]:
    starter_dir = root / "starter"
    if not starter_dir.is_dir():
        return False, "缺失 starter/ 目录"
    errs = _check_anti_cheat_tests(starter_dir)
    for tf in target_files:
        fp = starter_dir / tf
        if not fp.is_file():
            errs.append(f"缺失目标源码文件: starter/{tf}")
            continue
        code = fp.read_text(encoding="utf-8", errors="ignore")
        for bad_id in FORBIDDEN_TEST_HARDCODED_IDS:
            if bad_id in code:
                errs.append(f"疑似在通用底座 starter/{tf} 中硬编码测试单号: {bad_id}")
    if errs:
        return False, " | ".join(errs)
    ok, msg = _run_pytest(starter_dir, ["tests/test_tech_foundation.py", "-k", test_filter, "-q"])
    if not ok:
        return False, f"{label} 测试未通过: {msg}"
    return True, f"{label} 独立验证通过 ({msg})"


def check_task_log(root: Path) -> tuple[bool, str]:
    errs = _check_nonempty_files(root, ["student-project/07_delivery/ai_agent_task_log.md"])
    if errs:
        return False, " | ".join(errs)
    return True, "student-project/07_delivery/ai_agent_task_log.md 已留痕就绪"


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify FDE Bootcamp 2.0 Day 3 deliverables step by step.")
    parser.add_argument("--project-dir", default=".", help="Path to student project root (default: .)")
    parser.add_argument(
        "--step",
        default="all",
        choices=["smoke", "arch", "plan", "t1", "t2", "t3", "t4", "all"],
        help="Step to verify",
    )
    args = parser.parse_args()

    root = Path(args.project_dir).resolve()
    print("=== FDE 2.0 Day 3（架构 ADR → T1–T8 计划 → 通用底座 T1–T4）分层验收体检 ===")
    print(f"目标工程目录: {root} | 检查范围: {args.step}\n")

    if not root.is_dir():
        print(f"[FAIL] PROJECT_DIR: 目录不存在 -> {root}")
        return 1

    steps: list[tuple[str, tuple[bool, str]]] = []
    if args.step in ("smoke", "all"):
        steps.append(("DAY3_STEP0_SMOKE", check_smoke(root)))
    if args.step in ("arch", "all"):
        steps.append(("M5_ARCH_AND_TECH_ADR", check_arch(root)))
    if args.step in ("plan", "all"):
        steps.append(("M6_ORTHOGONAL_DEV_PLAN", check_plan(root)))
    if args.step in ("t1", "all"):
        steps.append(
            (
                "LAYER2_T1_PROMPTS",
                check_task(
                    root,
                    task_key="t1",
                    test_filter="test_t1",
                    target_files=["src/agent/prompts.py"],
                    label="T1 Prompt & Schema",
                ),
            )
        )
    if args.step in ("t2", "all"):
        steps.append(
            (
                "LAYER2_T2_VERSIONED_RAG",
                check_task(
                    root,
                    task_key="t2",
                    test_filter="test_t2",
                    target_files=["src/rag/retriever.py"],
                    label="T2 版本化 RAG",
                ),
            )
        )
    if args.step in ("t3", "all"):
        steps.append(
            (
                "LAYER2_T3_FSM_AND_RULES",
                check_task(
                    root,
                    task_key="t3",
                    test_filter="test_t3",
                    target_files=["src/rules/fsm_gateway.py", "src/rules/rule_engine.py"],
                    label="T3 规则与 FSM 内核",
                ),
            )
        )
    if args.step in ("t4", "all"):
        steps.append(
            (
                "LAYER2_T4_SECURITY",
                check_task(
                    root,
                    task_key="t4",
                    test_filter="test_t4",
                    target_files=["src/security/access_control.py"],
                    label="T4 安全三件套",
                ),
            )
        )
    if args.step == "all":
        steps.append(("DAY3_TASK_LOG", check_task_log(root)))

    passed = 0
    for name, (ok, msg) in steps:
        tag = "[PASS]" if ok else "[FAIL]"
        print(f"{tag} {name}: {msg}")
        if ok:
            passed += 1

    print(f"\n汇总结果: {passed} / {len(steps)} 项通过")
    if passed == len(steps):
        print("🎉 所选 Day 3 检查项全部通过！第 2 层通用技术底座已独立绿灯。")
        return 0
    print("⚠️ 存在未通过项，请对照上方提示与《参考成果样本_Day3完成态》修正后重跑。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
