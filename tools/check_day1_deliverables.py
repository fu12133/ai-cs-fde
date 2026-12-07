#!/usr/bin/env python3
"""Day 1 (M1 -> M2 -> M3) 分步与全量交付物自动化体检脚本。

用法：
  .venv/bin/python tools/check_day1_deliverables.py --project-dir . --step m1
  .venv/bin/python tools/check_day1_deliverables.py --project-dir . --step m2
  .venv/bin/python tools/check_day1_deliverables.py --project-dir . --step m3
  .venv/bin/python tools/check_day1_deliverables.py --project-dir . --step all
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
    print(f"[FAIL] ENV_DEPS: 缺少依赖 ({exc})。请使用项目虚拟环境运行：.venv/bin/python tools/check_day1_deliverables.py ...")
    raise SystemExit(1)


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
            if "[填写" in txt:
                errs.append(f"文件尚未填写完成（含未替换占位符 [填写...]）：{rel}")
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
        errs.append(f"{yaml_rel}: 含未替换占位符（[填写...] 或 # TODO(...)），请先结合业务数据填写完整")
    for err in sorted(validator.iter_errors(data), key=str):
        path_str = ".".join(str(p) for p in err.path) or "<root>"
        errs.append(f"{yaml_rel} [{path_str}]: {err.message}")
    return data, errs


def check_m1(root: Path) -> tuple[bool, str]:
    errs = _check_nonempty_files(
        root,
        [
            "student-project/01_business_discovery/problem_statement.md",
            "student-project/01_business_discovery/five_whys.md",
            "student-project/01_business_discovery/fact_assumption_unknown.md",
            "student-project/01_business_discovery/stakeholder_raci_and_delivery_plan.md",
        ],
    )
    sr_fp = root / "student-project/01_business_discovery/stakeholder_raci_and_delivery_plan.md"
    if sr_fp.is_file():
        sr_txt = sr_fp.read_text(encoding="utf-8", errors="ignore")
        for kw in ("Stakeholder", "RACI", "Delivery"):
            if kw.lower() not in sr_txt.lower():
                errs.append(f"stakeholder_raci_and_delivery_plan.md 缺少关键章节 ({kw})")
    data, schema_errs = _load_and_validate_yaml(
        root, "student-project/specs/discovery_brief.yaml", "schemas/discovery_brief.schema.json"
    )
    errs.extend(schema_errs)
    if isinstance(data, dict):
        brief = data.get("discovery_brief") or {}
        ctx = brief.get("enterprise_context") or {}
        if ctx.get("as_is_handling_time_seconds") != 408:
            errs.append(f"as_is_handling_time_seconds 应为 408，当前为 {ctx.get('as_is_handling_time_seconds')}")
        matrix = brief.get("fact_assumption_matrix") or []
        facts = [x for x in matrix if isinstance(x, dict) and x.get("type") == "fact"]
        assumptions = [x for x in matrix if isinstance(x, dict) and x.get("type") == "assumption"]
        if not facts:
            errs.append("fact_assumption_matrix 至少需要 1 条 type=fact 记录")
        if not assumptions:
            errs.append("fact_assumption_matrix 至少需要 1 条 type=assumption 记录")
        for item in facts:
            stmt = str(item.get("statement", ""))
            if "70%" in stmt and ("替代" in stmt or "人力" in stmt):
                errs.append(
                    f"语义红线拦截 ({item.get('item_id')}): 未经证实的“替代 70% 人力”不得标记为 fact，请移入 assumption"
                )
    if errs:
        return False, " | ".join(errs)
    return True, "M1 文档齐备，discovery_brief.yaml 通过 Schema 校验且事实/假设分层合规（408s 基线锁定）"


def check_m2(root: Path) -> tuple[bool, str]:
    errs = _check_nonempty_files(root, ["student-project/03_scenario_data/scenario_cards.md"])
    sc_data, sc_errs = _load_and_validate_yaml(
        root, "student-project/specs/scenario_cards.yaml", "schemas/scenario_cards.schema.json"
    )
    errs.extend(sc_errs)
    if isinstance(sc_data, dict):
        scenarios = sc_data.get("scenarios") or []
        excluded = sc_data.get("excluded_high_risk_scenarios") or []
        if not (1 <= len(scenarios) <= 3):
            errs.append(f"首期 MVP 场景数量必须收敛为 1–3 个，当前为 {len(scenarios)}")
        if len(excluded) < 1:
            errs.append("excluded_high_risk_scenarios 至少需显式排除 1 项高危场景")

    act_data, act_errs = _load_and_validate_yaml(
        root, "student-project/specs/m5-actor-model.yaml", "schemas/m5_actor_model.schema.json"
    )
    errs.extend(act_errs)
    if isinstance(act_data, dict):
        roles = {a.get("role_code") for a in (act_data.get("actors") or []) if isinstance(a, dict)}
        for req_role in ("AI_AGENT", "FINANCE_APPROVER"):
            if req_role not in roles:
                errs.append(f"m5-actor-model.yaml 缺少必需角色 {req_role}")
        gates = act_data.get("decision_gates") or []
        dg1 = next((g for g in gates if isinstance(g, dict) and g.get("gate_id") == "DG-001"), None)
        if not dg1:
            errs.append("m5-actor-model.yaml 缺少大额审批闸口 DG-001")
        elif dg1.get("human_final_authority") is not True:
            errs.append("DG-001 必须设置 human_final_authority: true")

    if errs:
        return False, " | ".join(errs)
    return True, "M2 场景矩阵（<=3 MVP + 高危排除）与人机权责边界（4 角色 + DG-001）全部合规"


def check_m3(root: Path) -> tuple[bool, str]:
    errs = _check_nonempty_files(
        root,
        [
            "student-project/02_domain_model/domain_model.md",
            "student-project/02_domain_model/state_machine.md",
        ],
    )
    m1_data, m1_errs = _load_and_validate_yaml(
        root, "student-project/specs/m1-object-model.yaml", "schemas/m1_object_model.schema.json"
    )
    errs.extend(m1_errs)
    if isinstance(m1_data, dict):
        roots = m1_data.get("aggregate_roots") or []
        if not (3 <= len(roots) <= 5):
            errs.append(f"聚合根数量应遵循 7±2 收敛在 3–5 个，当前为 {len(roots)}")
        has_cents = False
        as_root = None
        for r in roots:
            if not isinstance(r, dict):
                continue
            if r.get("name") == "AfterSalesOrder":
                as_root = r
            srefs = r.get("scalar_references") or {}
            if not isinstance(srefs, dict):
                errs.append(f"{r.get('name')} 的 scalar_references 必须为键值映射")
            else:
                for k, v in srefs.items():
                    if not isinstance(v, str):
                        errs.append(f"禁止物理嵌套：{r.get('name')}.scalar_references.{k} 必须为标量类型字符串")
            attrs = r.get("attributes") or {}
            if any("cents" in str(ak) for ak in attrs):
                has_cents = True
        if not has_cents:
            errs.append("金额字段必须使用整数分（*_cents）")
        if not as_root or not isinstance(as_root.get("state_machine"), dict):
            errs.append("m1-object-model.yaml 必须为 AfterSalesOrder 定义 state_machine")
        else:
            states = set(as_root["state_machine"].get("states") or [])
            missing_st = {"ITEM_SHIPPED", "STATUS_PENDING_APPROVAL", "REFUNDED"} - states
            if missing_st:
                errs.append(f"AfterSalesOrder 状态机缺少关键状态: {sorted(missing_st)}")

    if errs:
        return False, " | ".join(errs)
    return True, "M3 领域本体（3–5 聚合根、纯标量外键、整数分 cents）与 AfterSalesOrder FSM 全部合规"


def check_task_log(root: Path) -> tuple[bool, str]:
    errs = _check_nonempty_files(root, ["student-project/07_delivery/ai_agent_task_log.md"])
    if errs:
        return False, " | ".join(errs)
    return True, "student-project/07_delivery/ai_agent_task_log.md 已留痕就绪"


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify FDE Bootcamp 2.0 Day 1 deliverables step by step.")
    parser.add_argument("--project-dir", default=".", help="Path to student project root (default: .)")
    parser.add_argument("--step", default="all", choices=["m1", "m2", "m3", "all"], help="Step to verify")
    args = parser.parse_args()

    root = Path(args.project_dir).resolve()
    print("=== FDE 2.0 Day 1（M1 → M2 → M3）分层验收体检 ===")
    print(f"目标工程目录: {root} | 检查范围: {args.step}\n")

    if not root.is_dir():
        print(f"[FAIL] PROJECT_DIR: 目录不存在 -> {root}")
        return 1

    steps: list[tuple[str, tuple[bool, str]]] = []
    if args.step in ("m1", "all"):
        steps.append(("M1_BUSINESS_DISCOVERY", check_m1(root)))
    if args.step in ("m2", "all"):
        steps.append(("M2_SCENARIO_AND_ACTORS", check_m2(root)))
    if args.step in ("m3", "all"):
        steps.append(("M3_DOMAIN_AND_FSM", check_m3(root)))
    if args.step == "all":
        steps.append(("DAY1_TASK_LOG", check_task_log(root)))

    passed = 0
    for name, (ok, msg) in steps:
        tag = "[PASS]" if ok else "[FAIL]"
        print(f"{tag} {name}: {msg}")
        if ok:
            passed += 1

    print(f"\n汇总结果: {passed} / {len(steps)} 项通过")
    if passed == len(steps):
        print("🎉 所选 Day 1 检查项全部通过！")
        return 0
    print("⚠️ 存在未通过项，请对照上方提示与《参考成果样本_Day1完成态》修正后重跑。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
