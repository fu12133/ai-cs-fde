# 04｜8 个受控工具精确接口契约（Tool Specs）— 满分参考版

| # | 工具名 | 核心入参 | 前置与权限校验 | 返回状态码语义 | 审计事件名 |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | `get_customer_profile` | `customer_id`, `ctx` | FSM + `customer_id == ctx.customer_id` | `200`, `403(IDOR)`, `404` | `TOOL_CALL` / `SECURITY_IDOR_BLOCKED` |
| 2 | `get_order_detail` | `order_id`, `ctx` | FSM + `verify_ownership` 订单属主核对 | `200`, `403(IDOR)`, `404` | `TOOL_CALL` / `SECURITY_IDOR_BLOCKED` |
| 3 | `get_logistics_tracking` | `order_or_tracking_id`, `ctx` | FSM + 属主核对 + `simulate_timeout` 判断 | `200`, `403(IDOR)`, `404`, **`504(Timeout)`** | `TOOL_CALL` / `ERR_API_TIMEOUT` |
| 4 | `search_product_info` | `query`, `ctx` | FSM + `doc_id_prefixes=("FAQ-PROD","POL-RET")` + 版本过滤 | `200`（仅 `2026_Q1 active`） | `RAG_QUERY` |
| 5 | `search_service_policy` | `query`, `ctx` | FSM + `doc_id_prefixes=("POL-","SOP-")` + 版本过滤 | `200`（零 `2025_Q4`） | `RAG_QUERY` |
| 6 | `create_return_request` | `order_id`, `reason`, `ctx` | FSM + 属主 + 已签收(409) + `RuleEngine(R001-R005)` + `DG-001` | `200(APPROVED / PENDING DG-001)`, `403`, `404`, `409` | `RETURN_CREATED` / `DECISION_GATE_TRIGGERED` |
| 7 | `create_customer_ticket` | `customer_id`, `issue`, `order_id`, `reason_code`, `ctx` | FSM + 按 `reason_code` 分派技能组 | `201` | `TICKET_CREATED` |
| 8 | `transfer_to_human` | `session_id`, `reason_code`, `summary`, `ctx` | FSM + **强制校验 `reason_code` 与 `summary` 非空** | `200`, `400(空摘要拒转)` | `HUMAN_HANDOFF` |
