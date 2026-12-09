# 04｜提示词工程、上下文管理与完整对话执行流（Prompt & Context Design）— 满分参考版

> **对齐**：智体 · Day 3 · M5–M6（对应 `starter/src/agent/{prompts.py, router.py}` 与 PPT Slide 19 对话流）

## 1. System Prompt 职责边界与禁区

| 允许放入 Prompt 的内容 | 严禁放入 Prompt（必须代码确定性执行） |
| :--- | :--- |
| 角色定位、礼貌共情语气、多轮追问规范 | 7 天秒级退货时限算术、特殊类目拦截判断 |
| 只读上下文占位符 `{customer_id}`、`{session_id}` | `>= ¥1,000` 退款审批阈值放行或绕过判断 |
| 缺失单号时主动追问规则、超纲问题礼貌拒答 | 客户身份验证（不得由模型填参覆盖 `ctx.customer_id`） |
| 工具语义说明与严禁编造未查询订单/物流状态声明 | 退货政策版本选择（必须由 `retriever.py` 前置过滤 `2026_Q1`） |

## 2. 上下文管理、槽位追问与工具裁剪策略
1. **可信身份注入**：`session_id` 与 `customer_id` 由服务网关写入 `RuntimeContext`，System Prompt 仅作只读展示，工具内部统一以 `ctx.customer_id` 校验属主。
2. **结构化槽位追问**：当意图为查单、查物流或退货申请，但正则/LLM 均未提取到 `ORD-*` 或 `SF|ZTO|JD*` 主键时，Router 直接返回 `missing_slot_prompt`，**零工具调用、零编造**。
3. **FSM 工具动态裁剪**：`route_with_live_llm` 绑定 `TOOL_SCHEMAS` 前，先调 `FSMGateway.get_allowed_tools(current_as_status)` 过滤，处于 `ITEM_SHIPPED` 等非法的工具模型连 Schema 都看不到。

## 3. 完整对话执行流拆解（PPT P19 标准示例）

> **客户输入**：“我的订单还没收到，帮我看看什么时候能到。”（已认证会话 `CUST-0001`，未带订单号或已提取关联订单 `ORD-20261124-006`）

1. **L1 安全入站 & 幂等防重**：`detect_injection()` 放行；校验 `(session_id, message_id)` 未重复；检查 `operation_mode != human_only`。
2. **L2 FSM 状态门控**：读取售后状态并计算允许工具白名单（含 `get_order_detail`、`get_logistics_tracking`，剔除无关高危写工具）。
3. **L3 意图识别与槽位检查**：若用户未给出单号且上下文无默认待查单，直接追问“请提供订单号或运单号”；若给出 `ORD-20261124-006`，路由至 `get_order_detail` + `get_logistics_tracking`。
4. **L4 只读 API 执行**：校验 `verify_ownership`（属主不符返 `403`）；读取 OMS 订单与 TMS 物流节点/预计送达时间；若遇 `simulate_timeout=true` 精确返回 `504` 降级提示并分派物流专席，绝不误报 `404`。
5. **L5 响应合成 & 输出护栏**：生成包含物流节点与预计送达时间的回复，经 `inspect_output_guardrail()` 检查确认无明文 11 位手机号与违规承诺。
6. **L6 审计与灰度输出**：`AuditLogger` 落盘 `trace_id`；`copilot` 模式推送坐席工作台草稿确认，`auto` 模式直接回复。
