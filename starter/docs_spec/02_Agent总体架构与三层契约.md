# 02｜Agent 总体架构与三层开发契约

## 1. 六层受控 AI 控制平面

```text
用户输入 + session_id + customer_id + operation_mode
  │
  ├─▶ [L1 安全入站 & 幂等防重] 注入检测(detect_injection) + (session_id, message_id) 去重 + human_only 熔断
  ├─▶ [L2 FSM 工具门控] 根据 current_as_status 动态裁剪允许调用的 Tool 子集
  ├─▶ [L3 意图与槽位路由] route_deterministic / route_with_live_llm（缺订单号/运单号立即追问）
  ├─▶ [L4 受控工具与规则层] Order/Logistics/Return/Knowledge/Handoff → RuleEngine(R001-R005) → DecisionGate(DG-001)
  ├─▶ [L5 响应合成 & 输出护栏] inspect_output_guardrail 拦截违规承诺与明文手机号
  └─▶ [L6 全链路 Trace 审计] AuditLogger 落盘 + auto/copilot 草稿确认复检
```

## 2. 能力选型决策矩阵（何时用 Prompt / RAG / API / 确定性规则）

| 能力诉求 | 选型结论 | 严禁犯的错误 |
| :--- | :--- | :--- |
| 语气、追问缺失单号、越界礼貌拒答 | **System Prompt + Router** | 把 7 天时限或 1000 元阈值放进 Prompt 靠大模型“口算” |
| 商品保养、物流理赔、售后政策条文 | **版本化 RAG（Markdown + Frontmatter）** | 把订单实时状态放进 RAG；忽略 `effective_version` 召回旧版 |
| 订单金额、签收时间、物流节点、客户档案 | **纯只读 SQL/API Tool（带 IDOR + 504）** | 让 LLM 自由拼接 SQL 或绕过 `verify_ownership` |
| 退货资格（R001–R005）、状态跃迁、大额审批 | **确定性 RuleEngine + FSMGateway + DecisionGate** | 允许 AI 自己审批大额退款或跳步直接打款 |

## 3. 三层工程边界与 Day 3 / Day 4 开发映射

- **第 1 层（只读基础设施壳）**：`core/{config,db,audit_logger,decision_gate}.py`、`tools/{base,controlled_tools}.py`、`app.py`、`cli.py`。
- **第 2 层（Day 3 先建通用技术底座 T1–T4，与业务解耦）**：
  - `T1` `agent/prompts.py`：`SYSTEM_PROMPT_TEMPLATE`, `TOOL_SCHEMAS`
  - `T2` `rag/retriever.py`：`PolicyKnowledgeRetriever`（Frontmatter + 双字/词频检索 + 版本/前缀强过滤）
  - `T3` `rules/rule_engine.py` & `rules/fsm_gateway.py`：确定性规则执行与 FSM 状态门控内核
  - `T4` `security/access_control.py`：`detect_injection`, `verify_ownership`, `inspect_output_guardrail`
- **第 3 层（Day 4 装配云帆优选业务层 T5–T8）**：
  - `T5` R001–R005 与 `m1-object-model.yaml` 售后状态机业务语义联调
  - `T6` `tools/{order,logistics,return,handoff,knowledge}_tool.py` 全部 8 个受控工具实现
  - `T7` `agent/router.py` 确定性意图路由 + Live Tool Calling 路由
  - `T8` `agent/graph.py` LangGraph `StateGraph` 编排 + `handle_turn` + `confirm_copilot_response`
