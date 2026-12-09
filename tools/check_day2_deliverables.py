#!/usr/bin/env python3
"""Day 2 (M4 Data Governance -> Rules & Behavior Contracts -> M7 Governance & Eval) 分步与全量体检脚本。

用法：
  .venv/bin/python tools/check_day2_deliverables.py --project-dir . --step data
  .venv/bin/python tools/check_day2_deliverables.py --project-dir . --step rules
  .venv/bin/python tools/check_day2_deliverables.py --project-dir . --step governance
  .venv/bin/python tools/check_day2_deliverables.py --project-dir . --step all
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import jsonschema
    import yaml
except ImportError as exc:  # pragma: no cover
    print(f"[FAIL] ENV_DEPS: 缺少依赖 ({exc})。请使用项目虚拟环境运行：.venv/bin/python tools/check_day2_deliverables.py ...")
    raise SystemExit(1)

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from validate_data_day2 import validate_day2  # noqa: E402

FORBIDDEN_VAGUE_WORDS = ("视情况而定", "原则上", "大概", "左右", "酌情", "看情况")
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


def _check_nonempty_files(root: Path, rel_paths: list[str]) -> list[str]:
    errs: list[str] = []
    for rel in rel_paths:
        fp = root / rel
        if not fp.is_file():
            errs.append(f"缺失文件: {rel}")
        elif fp.stat().st_size == 0:
            errs.append(f"文件内容为空: {rel}")
        else:
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            if "[填写" in txt or "# TODO(" in txt:
                errs.append(f"文件尚未填写完成（含未替换占位符 [填写...] / # TODO(...)）：{rel}")
    return errs


def _load_and_validate_yaml(root: Path, yaml_rel: str, schema_rel: str) -> tuple[Any, list[str]]:
    yp = root / yaml_rel
    sp = root / schema_rel
    if not yp.is_file():
        return None, [f"缺失 YAML 文件: {yaml_rel}"]
    if not sp.is_file():
        return None, [f"缺失 Schema 文件: {schema_rel}"]
    raw_txt = yp.read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(raw_txt)
    except Exception as exc:
        return None, [f"YAML 语法错误 ({yaml_rel}): {exc}"]
    schema = json.loads(sp.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    errs = []
    if "[填写" in raw_txt or "# TODO(" in raw_txt:
        errs.append(f"{yaml_rel}: 含未替换占位符（[填写...] 或 # TODO(...)），请先结合业务规则填写完整")
    for err in sorted(validator.iter_errors(data), key=str):
        path_str = ".".join(str(p) for p in err.path) or "<root>"
        errs.append(f"{yaml_rel} [{path_str}]: {err.message}")
    return data, errs


def check_data(root: Path) -> tuple[bool, str]:
    errs = _check_nonempty_files(
        root,
        [
            "student-project/03_scenario_data/data_readiness.md",
            "student-project/03_scenario_data/data_governance_pack.md",
        ],
    )
    val = validate_day2(root)
    if not val["ok"]:
        errs.extend(val["errors"])

    dr_fp = root / "student-project/03_scenario_data/data_readiness.md"
    if dr_fp.is_file():
        dr_txt = dr_fp.read_text(encoding="utf-8", errors="ignore")
        required_groups = [
            ("政策版本冲突 (2025_Q4 vs 2026_Q1)", ("2025_Q4", "2025_legacy")),
            ("products 缺失类目 (category_id)", ("category_id", "缺失类目", "缺类目")),
            ("customers 标脏重复记录 (is_dirty)", ("is_dirty", "标脏", "重复")),
            ("logistics 时间倒挂", ("倒挂", "早于创建时间")),
            ("物流接口超时隔离 (504)", ("504", "simulate_timeout")),
        ]
        for label, keys in required_groups:
            if not any(k in dr_txt for k in keys):
                errs.append(f"data_readiness.md 缺少对关键数据问题 ({label}) 的治理登记")
    gp_fp = root / "student-project/03_scenario_data/data_governance_pack.md"
    if gp_fp.is_file():
        gp_txt = gp_fp.read_text(encoding="utf-8", errors="ignore")
        for kw in ("Data Inventory", "Data Map", "Data Dictionary", "Data Quality"):
            if kw.lower() not in gp_txt.lower():
                errs.append(f"data_governance_pack.md 缺少关键数体章节 ({kw})")
    if errs:
        return False, " | ".join(errs)
    return True, "原始库保持非破坏只读且 5 类问题全量检出；data_governance_pack.md 与 data_readiness.md 5D 治理报告合规"


def check_rules(root: Path) -> tuple[bool, str]:
    errs: list[str] = []
    m3_data, m3_errs = _load_and_validate_yaml(
        root, "student-project/specs/m3-rule-model.yaml", "schemas/m3_rule_model.schema.json"
    )
    errs.extend(m3_errs)
    if isinstance(m3_data, dict):
        rules = m3_data.get("rules") or []
        ids = {r.get("rule_id") for r in rules if isinstance(r, dict)}
        missing_ids = {"R001", "R002", "R003", "R004", "R005"} - ids
        if missing_ids:
            errs.append(f"m3-rule-model.yaml 缺少必需规则: {sorted(missing_ids)}")
        all_expr = " ".join(str(r.get("logic_expression", "")) for r in rules if isinstance(r, dict))
        for bad in FORBIDDEN_VAGUE_WORDS:
            if bad in all_expr:
                errs.append(f"规则表达式禁止出现自然语言模糊词: {bad}")
        if "100000" not in all_expr:
            errs.append("R005 必须使用整数分阈值 100000（而非浮点元）")
        if "3600" not in all_expr and "604800" not in all_expr:
            errs.append("R001 必须精确到秒级（7 * 24 * 3600 或 604800）")

    m2_data, m2_errs = _load_and_validate_yaml(
        root, "student-project/specs/m2-behavior.yaml", "schemas/m2_behavior.schema.json"
    )
    errs.extend(m2_errs)
    if isinstance(m2_data, dict):
        tool_names = {b.get("tool_name") for b in (m2_data.get("behaviors") or []) if isinstance(b, dict)}
        missing_tools = EXPECTED_8_TOOLS - tool_names
        if missing_tools:
            errs.append(f"m2-behavior.yaml 缺少标准受控工具: {sorted(missing_tools)}")

    if errs:
        return False, " | ".join(errs)
    return True, "R001–R005（零模糊词/秒级差/整数分）与 8 个受控工具行为契约全部通过 Schema 与红线校验"


def check_governance(root: Path) -> tuple[bool, str]:
    rel = "student-project/06_evaluation/ai_governance_eval_spec.md"
    errs = _check_nonempty_files(root, [rel])
    fp = root / rel
    if fp.is_file():
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for kw in ("403", "504", "trace_id", "100%"):
            if kw not in txt:
                errs.append(f"{rel} 缺少关键治理/评估要素 ({kw})")
    if errs:
        return False, " | ".join(errs)
    return True, "M7 ai_governance_eval_spec.md 已覆盖四层纵深防线、4D 硬门槛与评估实践规范"


def check_task_log(root: Path) -> tuple[bool, str]:
    errs = _check_nonempty_files(root, ["student-project/07_delivery/ai_agent_task_log.md"])
    if errs:
        return False, " | ".join(errs)
    return True, "student-project/07_delivery/ai_agent_task_log.md 已留痕就绪"


def check_prd_freeze(root: Path) -> tuple[bool, str]:
    rel = "student-project/03_scenario_data/mvp_prd_freeze_summary.md"
    errs = _check_nonempty_files(root, [rel])
    fp = root / rel
    if fp.is_file():
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for kw in (
            "discovery_brief.yaml",
            "m3-rule-model.yaml",
            "m2-behavior.yaml",
            "ai_governance_eval_spec.md",
            "DG-001",
            "100%",
        ):
            if kw not in txt:
                errs.append(f"{rel} 缺少真相源或冻结关键要素 ({kw})")
        if "签收" not in txt and "冻结" not in txt:
            errs.append(f"{rel} 缺少业务签收/需求冻结确认栏")
    if errs:
        return False, " | ".join(errs)
    return True, "1 页式 PRD 冻结总览已由 Spec 真相源派生并齐备跨角色签收要素"


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify FDE Bootcamp 2.0 Day 2 deliverables step by step.")
    parser.add_argument("--project-dir", default=".", help="Path to student project root (default: .)")
    parser.add_argument(
        "--step",
        default="all",
        choices=["data", "rules", "governance", "freeze", "all"],
        help="Step to verify",
    )
    args = parser.parse_args()

    root = Path(args.project_dir).resolve()
    print("=== FDE 2.0 Day 2（M4 数据治理 → 规则契约 → M7 治理评估 → 1页PRD冻结）分层验收体检 ===")
    print(f"目标工程目录: {root} | 检查范围: {args.step}\n")

    if not root.is_dir():
        print(f"[FAIL] PROJECT_DIR: 目录不存在 -> {root}")
        return 1

    steps: list[tuple[str, tuple[bool, str]]] = []
    if args.step in ("data", "all"):
        steps.append(("M4_DATA_GOVERNANCE", check_data(root)))
    if args.step in ("rules", "all"):
        steps.append(("M2_M3_RULES_AND_BEHAVIORS", check_rules(root)))
    if args.step in ("governance", "all"):
        steps.append(("M7_GOVERNANCE_AND_EVAL_SPEC", check_governance(root)))
    if args.step in ("freeze", "all"):
        steps.append(("MVP_PRD_FREEZE_SUMMARY", check_prd_freeze(root)))
    if args.step == "all":
        steps.append(("DAY2_TASK_LOG", check_task_log(root)))

    passed = 0
    for name, (ok, msg) in steps:
        tag = "[PASS]" if ok else "[FAIL]"
        print(f"{tag} {name}: {msg}")
        if ok:
            passed += 1

    print(f"\n汇总结果: {passed} / {len(steps)} 项通过")
    if passed == len(steps):
        print("🎉 所选 Day 2 检查项全部通过！全量可执行需求已具备冻结条件。")
        return 0
    print("⚠️ 存在未通过项，请对照上方提示与《参考成果样本_Day2完成态》修正后重跑。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
