---
name: fde-day1-discovery-modeling
description: 指导 CodeBuddy 与学员在 Day 1 按 M1（业务发现与证据分层）→ M2（场景优先级与人机权责）→ M3（领域本体与业务状态机）层层推进，产出业务需求基线与领域契约并通过 Gate 1 验收。
---

# FDE Day 1 业务发现与领域建模技能（M1 → M2 → M3）

当学员要求基于 `data/business/` 开展 Day 1 业务发现、场景筛选与人机边界划分、或领域本体与 FSM 建模时触发本技能。

## 1. 严禁越界红线
- **严禁修改原始输入数据**：绝对不可编辑 `data/business/` 下的任何 `.md` 或 `.csv` 文件。
- **严禁提前编写应用或测试代码**：Day 1 专注于产出业务需求基线、文档与 YAML 契约，禁止在 `starter/` 中编写 Python 应用代码。
- **严禁把未证实预期写进 Fact**：访谈 01 中“上线直接替代 70% 一线人力”必须归入 `assumption` 并附带验证计划，严禁标为 `fact`。
- **严禁残留空白模板占位符**：填写完成后不得在交付文档或 YAML 中保留 `[填写：...]`。
- **严禁物理实体嵌套**：`m1-object-model.yaml` 聚合根之间仅允许标量外键（`customer_id`、`order_id`、`product_id`），禁止嵌套对象字典或列表；金额一律使用整数分 `*_cents`。
- **严禁混淆 FSM 与新工作流**：FSM 定义的是业务对象本身的客观生命周期不变性（如未签收/未入库严禁跳步退款），不是 Day 3 的技术编排工作流。

## 2. 标准 M1 → M2 → M3 分步执行流程
1. **M1 业务发现**：先用 Python 验证 `data/business/business_metrics.csv`（30 天日均与 `91.0s / 405.2s / 85.1%`）与 `customer_tickets.csv`（`return_exchange + logistics_tracking = 128/200 = 64.0%`）；引导学员把素材包内的 5 份 M1 空白模板复制到 `student-project/` 后输出 Plan 并填写 `01_business_discovery/` 4 份文档与 `specs/discovery_brief.yaml`，运行 `--step m1`。
2. **M2 场景与人机权责**：统计 `data/business/scenario_catalog.csv`，按红线排除“无审批大额自动退款”，收敛 `<= 3` 个 MVP 场景，定义 4 角色与 `DG-001~003` 审批闸口，填写 `03_scenario_data/scenario_cards.md` 与 `specs/{scenario_cards,m5-actor-model}.yaml`，运行 `--step m2`。
3. **M3 领域本体与状态机**：收敛 4 个聚合根与 `AfterSalesOrder` 状态机，填写 `02_domain_model/{domain_model.md,state_machine.md}` 与 `specs/m1-object-model.yaml`，运行 `--step m3`。
4. **全量验收与审计日志**：引导学员在 `student-project/07_delivery/ai_agent_task_log.md` 记录本次采纳与打回要点，运行全量自检命令并原样贴出输出。

## 3. 最终自检命令
```bash
.venv/bin/python tools/check_day1_deliverables.py --project-dir . --step all
.venv/bin/python tools/gate_check.py --gate 1 --specs-dir ./student-project/specs
```
