---
name: fde-day2-data-rules-governance
description: 指导 CodeBuddy 与学员在 Day 2 完成 M4 非破坏数据治理、R001–R005 硬规则与 8 工具行为契约、以及 M7 AI 治理与评估规范，正式冻结全部可执行需求并通过 Gate 2。
---

# FDE Day 2 数据治理、硬规则与 M7 评估技能

当学员要求开展 Day 2 数据体检与治理、编写 `m3-rule-model.yaml` / `m2-behavior.yaml` 或制定 `ai_governance_eval_spec.md` 时触发本技能。

## 1. 严禁越界红线
- **严禁破坏性篡改原始数据**：绝对不可编辑 `data/database/*.csv` 修复脏数据，绝对不可删除或修改 `data/knowledge/return_policy_2025_legacy.md` 旧版政策文件。
- **严禁规则中出现自然语言模糊词**：`m3-rule-model.yaml` 禁止出现“视情况而定”“原则上”“大概”“左右”等模糊表达；时间必须精确到秒（`7 * 24 * 3600`），金额必须使用整数分（`100000`）。
- **严禁提前编写 `starter/` 应用代码**：Day 2 目标是冻结完整可执行需求规格，编码工作留待 Day 3–4。
- **严禁绕过机检或虚报结果**：必须原样贴出 `validate_data_day2.py`、`check_day2_deliverables.py` 与 `gate_check.py --gate 2` 输出。

## 2. 标准三步执行流程
1. **M4 数据治理**：运行 `validate_data_day2.py` 定位 5 类问题，完成 8 类数据盘点/Data Map/8 表字典/7 项质量检查写入 `03_scenario_data/data_governance_pack.md`，并按 PPT 5D 权重完成 `03_scenario_data/data_readiness.md`，运行 `--step data`。
2. **规则与行为契约**：梳理 `R001–R005` 可计算表达式与 8 受控工具三链路隔离，写入 `specs/{m3-rule-model,m2-behavior}.yaml`，运行 `--step rules`。
3. **M7 治理与评估前置**：制定四层安全防线、4D 硬门槛与评估好做法，写入 `06_evaluation/ai_governance_eval_spec.md`，运行 `--step governance`。
4. **1 页式 PRD 冻结总览自动派生（Zero Dual-Source Drift）**：只读汇总 6 份已校验 YAML + `data_readiness.md` + `ai_governance_eval_spec.md`，生成 1 页式业务签收封面 `03_scenario_data/mvp_prd_freeze_summary.md`（不得擅改原始 Spec 或杜撰新口径），运行 `--step freeze`。
5. **需求冻结与留痕**：更新 `07_delivery/ai_agent_task_log.md`，执行全量自检命令。

## 3. 最终自检命令
```bash
.venv/bin/python tools/validate_data_day2.py --project-dir .
.venv/bin/python tools/generate_prd_summary.py --project-dir .
.venv/bin/python tools/check_day2_deliverables.py --project-dir . --step all
.venv/bin/python tools/gate_check.py --gate 2 --specs-dir ./student-project/specs
```
