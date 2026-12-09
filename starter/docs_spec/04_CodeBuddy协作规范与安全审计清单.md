# 04｜CodeBuddy / Code Agent 协作规范与 7 项安全审计清单

## 1. 给 CodeBuddy 下指令的 6 步铁律（Spec-Driven Workflow）
1. **Context 先行**：每次只喂当前任务对应的文件（例如：`docs_spec/03` 中 T2 条目 + `src/rag/retriever.py` + `data/knowledge/` 示例 + `tests/test_tech_foundation.py::test_t2...`）。
2. **先 Plan 后写码**：要求 CodeBuddy 先列出修改思路与边界检查点，确认未违背架构选型后才允许写代码。
3. **写文件边界锁死**：每次提示词明确声明「**本次仅允许修改 `src/xxx.py`，严禁修改 `tests/`、`data/`、`core/`**」。
4. **红灯 → 绿灯小步提交**：每完成 1 个 Task（T1 → T8），立刻跑对应单条 `pytest` 验证；绿灯再进下一任务。
5. **代码安全互审**：所有功能绿灯后，加载项目内安全审查清单跑一遍 7 项审计。
6. **任务日志沉淀**：把每个 Task 的关键输入、AI 纠偏点、验收证据写入 `student-project/07_delivery/ai_agent_task_log.md`。

## 2. 防 AI 偷懒与作弊红线
- ❌ 严禁允许 AI 修改 `tests/*.py` 放宽断言；
- ❌ 严禁允许 AI 篡改 `data/` 原始数据（如删掉 `2025_Q4` 旧文档来代替代码过滤）；
- ❌ 严禁硬编码测试里的特定订单号当成通用规则（1v1 源码口试一问就穿帮）。

## 3. 7 项上线前必查安全审计清单
1. **输入注入防御**：Prompt 注入 / SQL 注入是否在工具执行前 100% 拦截并记审计？
2. **水平越权（IDOR）**：订单、物流、客户档案、退货接口是否全部绑定 `session_customer_id` 校验？
3. **RAG 版本物理隔离**：`enable_version_filter=True` 时是否绝对零召回 `2025_Q4` / `deprecated`？
4. **FSM 状态锁死与工具裁剪**：已发货/终态时是否彻底从 LLM Tool Schema 与执行器剔除危险写工具？
5. **资金与高危审批门（DG-001）**：金额是否全程用整数分（`refund_amount_cents`）比较？≥100000 分是否强制挂起等待人类财务角色审批？
6. **504 超时 vs 404 语义隔离**：上游物流/接口超时绝不能误报为“无此单号”。
7. **输出侧护栏**：AI 回复与 Copilot 人工编辑回复发前是否经过未授权承诺与 11 位明文手机号检查？
