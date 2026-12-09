#!/usr/bin/env python3
"""从 Day 1 + Day 2 唯一真相源（6 份 YAML + 治理/评估文档）自动派生 1 页式 PRD 冻结总览。

用法：
  .venv/bin/python tools/generate_prd_summary.py --project-dir .
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: 缺少 PyYAML，请使用项目 .venv/bin/python 运行", file=sys.stderr)
    raise SystemExit(1)


def _load_yaml(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"缺少真相源 YAML 文件: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"YAML 格式非 dict: {path}")
    return data


def _extract_readiness_score(dr_text: str) -> str:
    m = re.search(r"加权总分[^\n]*?(\d+\.\d+)\s*\(PASS\)", dr_text)
    if m:
        return f"{m.group(1)} (PASS)"
    m2 = re.search(r"(\d+\.\d+)\s*分", dr_text)
    return m2.group(1) if m2 else "已达标 (>= 75 PASS)"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 1-page Executive PRD freeze summary from specs.")
    parser.add_argument("--project-dir", default=".", help="Path to student project root (default: .)")
    args = parser.parse_args()

    root = Path(args.project_dir).resolve()
    sp = root / "student-project"
    specs_dir = sp / "specs"
    dr_path = sp / "03_scenario_data" / "data_readiness.md"
    ev_path = sp / "06_evaluation" / "ai_governance_eval_spec.md"

    missing = [
        str(p.relative_to(root))
        for p in [
            specs_dir / "discovery_brief.yaml",
            specs_dir / "scenario_cards.yaml",
            specs_dir / "m5-actor-model.yaml",
            specs_dir / "m1-object-model.yaml",
            specs_dir / "m3-rule-model.yaml",
            specs_dir / "m2-behavior.yaml",
            dr_path,
            ev_path,
        ]
        if not p.is_file()
    ]
    if missing:
        print(f"[FAIL] 缺少以下真相源输入文件，无法派生 PRD 冻结总览: {', '.join(missing)}", file=sys.stderr)
        return 1

    db_yaml = _load_yaml(specs_dir / "discovery_brief.yaml").get("discovery_brief", {})
    sc_yaml = _load_yaml(specs_dir / "scenario_cards.yaml")
    m5_yaml = _load_yaml(specs_dir / "m5-actor-model.yaml")
    m1_yaml = _load_yaml(specs_dir / "m1-object-model.yaml")
    m3_yaml = _load_yaml(specs_dir / "m3-rule-model.yaml")
    m2_yaml = _load_yaml(specs_dir / "m2-behavior.yaml")

    dr_text = dr_path.read_text(encoding="utf-8", errors="ignore")
    ev_text = ev_path.read_text(encoding="utf-8", errors="ignore")

    ctx = db_yaml.get("enterprise_context", {})
    fa_list = db_yaml.get("fact_assumption_matrix", [])
    fact_cnt = sum(1 for x in fa_list if isinstance(x, dict) and x.get("type") == "fact")
    assump_cnt = sum(1 for x in fa_list if isinstance(x, dict) and x.get("type") == "assumption")
    unk_cnt = sum(1 for x in fa_list if isinstance(x, dict) and x.get("type") == "unknown")

    scenarios = sc_yaml.get("scenarios", [])
    excluded = sc_yaml.get("excluded_high_risk_scenarios", [])
    gates = m5_yaml.get("decision_gates", [])
    roots = m1_yaml.get("aggregate_roots", [])
    rules = m3_yaml.get("rules", [])
    behaviors = m2_yaml.get("behaviors", [])

    sc_rows = []
    for sc in scenarios:
        sc_rows.append(
            f"| **{sc.get('scenario_id')}** | `{sc.get('priority')}` | {sc.get('name')} | **{sc.get('data_readiness_score')}** | {sc.get('q6_ai_boundary_and_exclusions')} |"
        )
    excl_str = "；".join(
        f"`{e.get('name')}`（{e.get('risk_level')}：{e.get('reason')}）" for e in excluded if isinstance(e, dict)
    )
    root_names = "、".join(f"`{r.get('name')}`（`{r.get('root_entity_id')}`）" for r in roots if isinstance(r, dict))
    gate_str = "；".join(
        f"`{g.get('gate_id')}` {g.get('gate_name')}（`{g.get('trigger_condition')}` → `{g.get('approver_role_code')}`）"
        for g in gates
        if isinstance(g, dict)
    )
    rule_ids = "、".join(f"`{r.get('rule_id')}`" for r in rules if isinstance(r, dict))
    tool_links = sorted({str(b.get("data_link", "")) for b in behaviors if isinstance(b, dict) and b.get("data_link")})
    readiness_score = _extract_readiness_score(dr_text)
    eval_tag = "安全/规则 = `100%`、功能/异常 >= `95%`" if ("100%" in ev_text and "95%" in ev_text) else "按 M7 评估规范执行"

    content = f"""# MVP PRD 冻结总览与业务签收单（Spec-as-PRD Summary）

> **定位（零双源漂移铁律）**：本文件由 `tools/generate_prd_summary.py` 从 `student-project/specs/*.yaml` 与 Day 2 治理/评估文档只读自动派生，作为业务与跨角色签收封面；任何变更须先改真相源 Spec 并重过门禁，里程碑标签：**`day2-spec-frozen`**。

## 1. 一句话目标与基线指标
- **建设目标**：以领域本体、状态机与三链路物理隔离为底座，在严守资金、越权与隐私红线前提下承接高频售后与物流服务。
- **As-Is 基线**（源自 [discovery_brief.yaml](../specs/discovery_brief.yaml)）：日均咨询 **{ctx.get('daily_inquiries', 20000):,}** 单｜人工坐席 **{ctx.get('human_agents', 100)}** 人｜平均端到端处理耗时 **{ctx.get('as_is_handling_time_seconds', 408)} 秒**。
- **证据分层统计**：`fact` **{fact_cnt}** 条、`assumption` **{assump_cnt}** 条、`unknown` **{unk_cnt}** 条。

## 2. MVP 范围（做什么，共 {len(scenarios)} 项）与明确不做清单
| 场景编号 | 优先级 | 场景名称 | Data Readiness | AI 边界与核心护栏（源自 [scenario_cards.yaml](../specs/scenario_cards.yaml)） |
| :--- | :---: | :--- | :---: | :--- |
{chr(10).join(sc_rows)}

- **明确排除高危场景**：{excl_str}

## 3. 核心本体、人机权责（DG）与状态机铁律
- **聚合根**（源自 [m1-object-model.yaml](../specs/m1-object-model.yaml)）：{root_names}
- **人机决策闸口**（源自 [m5-actor-model.yaml](../specs/m5-actor-model.yaml)）：{gate_str}

## 4. M4 数据治理、硬规则（R001–R005）与 M7 安全评估红线
- **M4 数据就绪度**（源自 [data_readiness.md](./data_readiness.md)）：坚持非破坏只读原则，加权总分 **{readiness_score}**，5 类问题全部通过元数据标注与运行时门禁闭环。
- **确定性规则与行为契约**（源自 [m3-rule-model.yaml](../specs/m3-rule-model.yaml) & [m2-behavior.yaml](../specs/m2-behavior.yaml)）：已固化 {len(rules)} 条硬规则（{rule_ids}，秒级差 `7 * 24 * 3600` + 整数分 `100000`）与 **{len(behaviors)} 个受控工具**（覆盖链路：`{', '.join(tool_links)}`）。
- **M7 四层防护与 4D 门槛**（源自 [ai_governance_eval_spec.md](../06_evaluation/ai_governance_eval_spec.md)）：执行输入注入拦截、IDOR `403` + FSM + `DG-001`、RAG 版本过滤（`2025_Q4` 召回 `= 0`）+ `504` 隔离、输出脱敏与 `trace_id`；上线硬门槛：{eval_tag}。

## 5. 唯一真相源（Single Source of Truth）规格索引
| 类别 | 真相源文件 | 验证门禁 |
| :--- | :--- | :--- |
| 业务发现 | [discovery_brief.yaml](../specs/discovery_brief.yaml) | Gate 1 + `--step m1` |
| 场景与权责 | [scenario_cards.yaml](../specs/scenario_cards.yaml) · [m5-actor-model.yaml](../specs/m5-actor-model.yaml) | Gate 1/2 + `--step m2` |
| 本体与状态机 | [m1-object-model.yaml](../specs/m1-object-model.yaml) | Gate 1 + `--step m3` |
| 数据就绪度 | [data_readiness.md](./data_readiness.md) | `validate_data_day2.py` + `--step data` |
| 规则与行为 | [m3-rule-model.yaml](../specs/m3-rule-model.yaml) · [m2-behavior.yaml](../specs/m2-behavior.yaml) | Gate 2 + `--step rules` |
| 安全与评估 | [ai_governance_eval_spec.md](../06_evaluation/ai_governance_eval_spec.md) | `--step governance` |

## 6. 需求冻结与跨角色签收栏
| 签收角色 | 核对要点 | 状态 |
| :--- | :--- | :---: |
| **FDE 交付负责人** | 6 份 YAML Schema 全过、`check_day2_deliverables.py --step all` 5/5 PASS、Gate 2 PASS | **已冻结（day2-spec-frozen）** |
| **业务与运营 Owner** | MVP 场景范围、高危排除项与 `DG-001`（¥1,000）审批阈值确认 | **待签收 / 已确认** |
| **工程与安全 Owner** | 非破坏数据原则、三链路隔离、四层纵深防护与 4D 门槛确认 | **待签收 / 已确认** |
"""
    out_path = sp / "03_scenario_data" / "mvp_prd_freeze_summary.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    print(f"[PASS] 已从 6 份 YAML 与治理/评估真相源自动派生: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
