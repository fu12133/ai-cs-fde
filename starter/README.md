# 云帆优选受控 AI 客服系统 — FDE 实战营 2.0 纯净三层开发骨架

本工程仅提供 **第 1 层基础设施壳 + 统一接口契约 + 全量自动化测试集**；所有 Prompt、RAG 检索引擎、规则引擎、有限状态机、安全护栏、8 个受控业务工具、路由与 LangGraph 主编排均需你借助 **CodeBuddy（AI 编程助手）** 按 `docs_spec/` 全量规范从零实现。

> **什么叫 Spec + CodeBuddy（规范驱动 AI 编程）？**
> - **Spec（工程规范契约）** = 写代码前先钉死的“工程合同”，包括：`docs_spec/` 需求文档（PRD）、接口签名与异常约定、`data/specs/` 领域模型与规则、以及 `tests/` 自动化测试断言；
> - **CodeBuddy（Code Agent）** = 你的 AI 编程搭档（如腾讯 CodeBuddy / Cursor / Claude Code）；
> - **Spec + CodeBuddy** = 你负责把需求、架构与边界契约讲透并审阅验收，CodeBuddy 负责严格按契约高效率编写实现代码，彻底杜绝“口头一句聊天、AI 自由乱写”。

## 一、三层代码地图（严禁越界修改）

| 层级 | 目录 / 文件 | 职责与修改权限 |
| :--- | :--- | :--- |
| **第 1 层：预置基础设施壳** | `app.py`, `cli.py`, `check_env.py`, `specs_templates/`<br>`src/core/{config,db,audit_logger,decision_gate}.py`<br>`src/tools/{base,controlled_tools}.py`<br>`tests/` 全部 4 个测试文件 | **只读底座！严禁修改。**<br>提供 UI/CLI 入口、SQLite 种子数据加载、Trace 审计、人工审批引擎及机器验收测试。 |
| **第 2 层：Day 3 通用技术底座<br>（T1–T4，与具体业务解耦）** | `T1` `src/agent/prompts.py`<br>`T2` `src/rag/retriever.py`<br>`T3` `src/rules/{rule_engine,fsm_gateway}.py`<br>`T4` `src/security/access_control.py` | **Day 3 下午从零编写。**<br>目标：写出可复用到任意行业项目的 Prompt 注册中心、版本过滤 RAG、规则/FSM 内核与输入输出安全网关。 |
| **第 3 层：Day 4 云帆优选业务开发<br>（T5–T8，挂载业务逻辑）** | `T5` R001–R005 退货规则与售后状态图挂载<br>`T6` `src/tools/{order,logistics,return,handoff,knowledge}_tool.py`<br>`T7` `src/agent/router.py` ｜ `T8` `src/agent/graph.py` | **Day 4 全天从零编写。**<br>目标：基于第 2 层底座完成 8 个受控工具（防越权/504/DG-001/禁空摘要）、双模式路由与 LangGraph 6 层主编排。 |

## 二、全量工程规范文档（直接喂给 CodeBuddy）

- [`docs_spec/01_全量需求规格说明书_PRD.md`](./docs_spec/01_全量需求规格说明书_PRD.md)
- [`docs_spec/02_Agent总体架构与三层契约.md`](./docs_spec/02_Agent总体架构与三层契约.md)
- [`docs_spec/03_全量开发计划与测试矩阵_T1_to_T8.md`](./docs_spec/03_全量开发计划与测试矩阵_T1_to_T8.md)
- [`docs_spec/04_CodeBuddy协作规范与安全审计清单.md`](./docs_spec/04_CodeBuddy协作规范与安全审计清单.md)

## 三、每日机器验收命令（在当前工程目录执行）

```bash
# 说明：请先激活项目虚拟环境（若直接调用项目共享环境可用 ../reference/.venv/bin/python）
PY=python3

# Day 0：环境与第1层基础壳冒烟（必须 100% 绿灯）
$PY check_env.py --pre-camp-pass
$PY -m pytest tests/test_framework_smoke.py -v

# Day 3：通用技术底座 T1-T4 验收（必须 100% 绿灯）
$PY -m pytest tests/test_tech_foundation.py -v

# Day 4：全量业务与安全单测 T5-T8 验收（必须 7/7 绿灯）
$PY -m pytest tests/test_unit_core.py -v

# Day 5：24 条 4D 对抗压测总验收（必须 24/24 绿灯）
LLM_MODE=mock $PY -m pytest tests/test_4d_adversarial.py -v
```
