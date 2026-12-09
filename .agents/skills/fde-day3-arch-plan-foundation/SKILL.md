---
name: fde-day3-arch-plan-foundation
description: 指导 CodeBuddy 与学员在 Day 3 完成 M5 架构与技术选型 ADR、T1–T8 开发计划拆解以及第 2 层通用技术底座（T1–T4）编码与单测验证。
---

# FDE Day 3 架构选型、开发计划与通用底座开发技能

当学员要求开展 Day 3 架构设计、ADR 技术选型、T1–T8 开发计划拆解或编写 `T1–T4`（`prompts.py`、`retriever.py`、`fsm_gateway.py`、`rule_engine.py`、`access_control.py`）时触发本技能。

## 1. 严禁越界红线
- **先架构与计划（Gate 3），后写底座代码**：未通过 `--step arch` 与 `--step plan` 前，严禁动手写 `starter/src/` 业务/底座代码。
- **严禁篡改测试或基础设施**：绝对不可修改 `starter/tests/*.py`（禁止放宽断言或删减用例）、`starter/src/core/*.py` 与 `data/` 下原始数据/知识文档。
- **单 Task 隔离与文件白名单**：`T1–T4` 每次仅允许修改当前任务对应的 1–2 个文件，必须先输出 Plan 等待学员确认。
- **严禁在底座硬编码业务实例或提前写 Day 4 代码**：`T1–T4` 属于第 2 层通用底座，禁止硬编码特定 `ORD-*` / `CUST-*` 测试单号；严禁在 Day 3 编写 `starter/src/tools/*_tool.py`、`starter/src/agent/router.py` 或 `starter/src/agent/graph.py`。

## 2. 标准分步推进流程
1. **Step 0**：确认 `starter/` 与 `data/specs/*.yaml` 已装入，通过 `--step smoke`。
2. **M5 上午 3 步设计主线（To-Be → 全栈架构 → 选型 ADR）**：先对照 As-Is（408s）重塑 `workflow.md`，再完成覆盖前端/后端网关/Agent控面/数据存储的 `architecture.md` 与 `tool_specs.md`，最后完成两层全栈与 LangGraph 选型 `tech_selection_adr.md`，通过 `--step arch` 与 `gate_check.py --gate 3`。
3. **正交开发计划**：输出含 T1–T8 五要素合同的 `04_architecture/implementation_plan.md`，通过 `--step plan`。
4. **底座 T1 → T4 依次编码**：逐个完成 `T1 -> T2 -> T3 -> T4`，每步跑 `--step tX` 绿灯再进下一步。
5. **收工验收与留痕**：更新 `07_delivery/ai_agent_task_log.md`，运行 `--step all` 确认 8/8 `[PASS]`。

## 3. 最终自检命令
```bash
.venv/bin/python tools/check_day3_deliverables.py --project-dir . --step all
.venv/bin/python tools/gate_check.py --gate 3 --specs-dir ./student-project/specs
```
