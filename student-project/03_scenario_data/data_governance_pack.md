# 03｜数据资产清单、数据地图、数据字典与质量核查（Data Governance Pack）

> **对齐**：数体 · Day 2 · M4 数据就绪（对应 PPT P13–15：8 类资产、3 条处理链路、表字段字典与 7 项质量核查）

## 1. Data Inventory（8 类数据资产清单）

前五类是已发放的结构化数据，第六类是非结构化知识，第七和第八类为离线分析资产。Data Owner 为建议的业务归口，待正式确认。订单事实源 OMS 和物流查询源 TMS 来自 Day 1 契约。商品中心、CRM、售后中心等来源沿用课程模板，待系统归属确认。

| 数据类别 | 来源系统 | 本地文件 / 表名 | 主要用途 | Data Owner（建议） | PII / 权限要求 |
| --- | --- | --- | --- | --- | --- |
| 商品主数据 | 商品中心 | `data/database/products.csv` | 按商品 ID 查询价格、状态和类目，为依赖类目的规则提供输入 | 商品运营 | 价格、类目和状态走结构化查询。类目缺失时保留空值，交商品负责人核对 |
| 订单流水 | OMS | `data/database/orders.csv` | 查询订单状态、金额和签收事实 | 订单运营 | 以已认证的 `customer_id` 逐单核验属主，只读查询 |
| 物流流水 | TMS | `data/database/logistics.csv` | 按订单查询运单与配送状态 | 仓配物流运营 | 继承订单属主校验，仅返回授权范围内的物流字段 |
| 售后流水 | 售后中心 | `data/database/after_sales.csv` | 查询售后状态、关联原订单、核对退款事实 | 售后运营 | 读时核验售后单和原订单的客户一致性。发起操作须经过业务规则和适用审批 |
| 客户主数据 | CRM | `data/database/customers.csv` | 身份核验、客户标识与会员属性 | 客户或会员运营 | 姓名和手机号按最小权限访问。对客展示手机号时脱敏 |
| 非结构化知识 | 知识库 | `data/knowledge/` 下的 5 份政策、指南、FAQ 和 SOP | 支持政策、商品使用和客服流程检索，文档版本见第 3 节 | 售后政策负责人、仓配物流运营、商品运营、客服运营，按文档归口 | 保留废止版本用于归档。现行检索按状态、版本、适用范围及访问权限过滤 |
| 历史对话／工单样本 | 客服平台（模板来源） | 模板列出 `customer_tickets.csv`、`conversation_samples.jsonl` | 离线做痛点统计与评估取样 | 客服质检 | 文件范围待核对。对话可能含个人信息，仅授权访问并对评估样本脱敏 |
| 服务评价 | 工单／评价（模板来源） | 模板列出 `business_metrics.csv` 的 `csat_percent` | 满意度趋势、上线前后复盘 | 客服质量 | 文件和字段口径待核对。分析按聚合指标使用 |

## 2. Data Map（数据流向关系图与三类数据处理链路）

五张 CSV 的逻辑关系如下。箭头从引用字段指向被引用的标识。五张表均通过授权的结构化查询访问，原始表不进入 RAG。

```text
orders.customer_id       → customers.customer_id
orders.product_id        → products.product_id（能唯一关联商品时）
logistics.order_id       → orders.order_id
after_sales.order_id     → orders.order_id
after_sales.customer_id  → customers.customer_id
```

- **物流关联**。`orders` 和 `logistics` 前 5 行的订单号及运单号逐一匹配。按 `order_id` 查询 TMS，订单侧 `tracking_number` 用于交叉核对。售后侧运单号与发货运单表的关系待确认。
- **售后属主**。同一售后单的 `after_sales.customer_id` 须等于关联订单的 `orders.customer_id`。售后样本中的订单号均超出订单表前 5 行，归属和引用完整性待全表验证。
- **主数据关联**。前 5 行的订单引用了超出商品表前 5 行的 `PROD-0006`，待全表验证。`products.category_id` 的外键目标在本批 5 张表中未见。手机号出现多条匹配时，以已认证身份或转人工核验取得客户 ID，不按手机号合并记录或择一归属。

| 处理链路 | 流向与边界 |
| --- | --- |
| 知识类问题 | Markdown Frontmatter → 按 `status=active`、课程当前版本 `2026_Q1` 和访问权限过滤 → 核对政策对当前问题的适用性 → `PolicyKnowledgeRetriever` 返回带来源的知识。历史订单如需按业务日期选择政策，由政策负责人确认有效区间。客服 SOP 按授权范围检索 |
| 实时状态问题 | 从已认证会话取得 `ctx.customer_id` → `verify_ownership` 逐单核验订单属主 → OMS、TMS 或售后中心只读查询。`403` 表示授权未通过，`404` 表示授权查询未找到记录，`504` 表示上游超时。这三个结果分别处理 |
| 业务操作问题 | 核验身份和属主 → `FSMGateway` 核验业务状态 → `RuleEngine` 执行适用的确定性规则 → 命中 `DG-001` 时送持证 `FINANCE_APPROVER` 终审 → `AuditLogger` 记录决策和结果。退款金额达到 `100000` 分进入 `DG-001`，退款仍须满足适用的业务前置条件及支付确认 |

## 3. Data Dictionary（表字段与知识库 Frontmatter 数据字典）

### 3.1 已发放的 5 张物理表

键为按表头与 Day 1 契约识别的逻辑键。类型表示业务解释，CSV 中的时间戳按样本中的带时区文本记录。样本未验证全表唯一性、字段必填性或引用完整性。

| 表名 | 标识与引用 | 字段与逻辑类型 | 样本证据与治理口径 |
| --- | --- | --- | --- |
| `customers` | PK 候选 `customer_id` | 字符串 `customer_id`、`name`、`phone`、`tier`、`dirty_note`；时间戳 `created_at`；布尔 `is_dirty` | 前 5 行手机号未见重复，重复范围待探查。`phone` 保持字符串并按需脱敏。多个客户匹配同一号码时保留全部原记录，靠已认证身份或人工复核确认 |
| `products` | PK 候选 `product_id`；`category_id` 的外键目标待确认 | 字符串 `product_id`、`name`、`category_id`、`status`；整数分 `price_cents`；布尔 `is_customized`、`is_perishable` | 前 5 行均有类目，缺失范围待探查。缺失时保留空值。依赖类目的规则暂停自动判定，由商品负责人核对 |
| `orders` | PK 候选 `order_id`；FK `customer_id → customers.customer_id`，`product_id → products.product_id`（可选） | 字符串 `order_id`、`customer_id`、`product_id`、`tracking_number`、`order_status`；整数分 `total_amount_cents`；时间戳 `signed_at`、`created_at`；布尔 `is_used` | 金额和状态以 OMS 为准，订单金额为非负整数分。读取详情前核验属主。无法唯一关联商品时不推导 `product_id` |
| `logistics` | PK 候选 `tracking_number`；FK `order_id → orders.order_id` | 字符串 `tracking_number`、`order_id`、`carrier`、`logistics_status`、`current_node`；时间戳 `estimated_delivery`、`updated_at`；布尔 `simulate_timeout` | 前 5 行均为已签收，且 `estimated_delivery` 为空。跨承运商的运单号唯一性、时间倒挂和超时数量待探查 |
| `after_sales` | PK 候选 `after_sales_id`；FK `order_id → orders.order_id`、`customer_id → customers.customer_id` | 字符串 `after_sales_id`、`order_id`、`customer_id`、`tracking_number`、`current_status`、`reason`；整数分 `refund_amount_cents`；时间戳 `created_at` | 原订单属主和售后单客户必须一致。退款金额为非负整数分且不超过可退余额。状态迁移以 Day 1 契约为准 |

售后 FSM 的 8 个状态为 `APPLIED`、`APPROVED`、`ITEM_SHIPPED`、`WAREHOUSE_RECEIVED`、`STATUS_PENDING_APPROVAL`、`REFUND_AUTHORIZED`、`REFUNDED` 和 `REJECTED`。允许的迁移由 [Day 1 领域契约](../specs/m1-object-model.yaml) 定义。

### 3.2 模板列出的其余 3 个对象

本次取样中未见这三张物理表。下列字段来自 Day 1 契约或课程模板，物理表名、字段类型和约束待后续核实。

| 对象 | 已有依据 | 待确认 |
| --- | --- | --- |
| `service_tickets` | Day 1 `ServiceTicket` 以 `ticket_id` 标识，必关联 `customer_id`，可关联 `order_id`、`after_sales_id`。契约字段为 `ticket_type`、`ticket_status`、`created_at` 和可选的 `resolution_summary` | 模板中的 `reason_code`、`skill_group`、`summary`、`status` 与契约的映射及物理表约束待确认 |
| `approval_requests` | 模板列出 `approval_id`、`gate_id`、`refund_amount_cents`、`approver_role_code`、`status`。Day 1 规定大额退款须由持证 `FINANCE_APPROVER` 在 `DG-001` 终审 | 审批凭据如何关联售后单及物理主外键待确认 |
| `audit_logs` | 模板列出 `id`、`trace_id`、`event_type`、`outcome` 和 `log_hash` | 事件字段定义、数据保留、权限和日志完整性校验方式待确认 |

### 3.3 知识库 Frontmatter

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `doc_id` | 字符串 | 用于标识文档及追溯引用 |
| `title` | 字符串 | 文档标题 |
| `effective_version` | 字符串 | 版本标签。前 10 行未见可据此确定具体生效起止日期的字段 |
| `status` | 字符串 | 样本值为 `active`、`deprecated`，用于区分现行检索候选和历史归档 |
| `replaced_by` | 可选字符串 | 替代版本的 `doc_id`，在旧版退货政策中可见 |

| 文档 | 文档 ID | 版本与状态 | 建议 Data Owner |
| --- | --- | --- | --- |
| `return_policy_2026_q1.md` | `POL-RET-2026Q1` | `2026_Q1`，`active`。对 2026 年 11 月样本订单的适用区间待确认 | 售后政策负责人 |
| `return_policy_2025_legacy.md` | `POL-RET-2025Q4` | `2025_Q4`，`deprecated`，由 `POL-RET-2026Q1` 替代。保留归档，排除出现行检索 | 售后政策负责人 |
| `shipping_policy.md` | `POL-SHIP-2026Q1` | `2026_Q1`，`active`。生效区间和可见范围待确认 | 仓配物流运营 |
| `product_faq.md` | `FAQ-PROD-2026Q1` | `2026_Q1`，`active`。生效区间和可见范围待确认 | 商品运营 |
| `customer_service_sop.md` | `SOP-CS-2026Q1` | `2026_Q1`，`active`。生效区间和对客可见范围待确认 | 客服运营 |

## 4. Data Quality Report（7 项治理检查清单）

### 4.1 探查结果与生产事故风险

在工程根目录运行 `.venv/Scripts/python.exe tools/validate_data_day2.py --project-dir .`，退出码 `0`，返回 `ok: true`、`errors: []`。脚本验证所需数据和预埋异常符合课程检查条件，下表记录仍需在生产链路治理的五类问题。

| 治理问题 | 脚本证据 | 生产事故风险 | 处置口径 |
| --- | --- | --- | --- |
| 客户重复手机号 | 100 条客户记录中有 2 条 `is_dirty=true`。脚本按标记计数，实际重复号码组数待核验 | 用手机号自动选客户可能串户，造成订单、物流或售后信息泄露，甚至把售后申请挂到他人订单 | 保留客户标识和原始记录。手机号命中多个客户时，凭已认证身份或人工复核确认 `customer_id`，再逐单核验属主 |
| 商品类目缺失 | 50 条商品中有 3 条 `category_id` 缺失 | 自动套用类目例外可能错误受理或拒绝退货，按类目汇总也可能漏计 | 保留空值，按 `product_id` 查询商品。依赖类目的判定转商品负责人核对 |
| 物流时间倒挂 | 260 条物流记录中有 2 条 `updated_at` 的时间戳文本早于关联订单的 `created_at` | 物流轨迹顺序失真，可能误报超时或提前推进售后流程 | 原样保留时间和时区。生产链路按时间戳及实际时区核实事件顺序，异常交仓配复核，依赖该时间的自动动作暂停 |
| 物流超时样本 | 1 条 `simulate_timeout=true`，运单 `SF10928374`。脚本确认模拟标记存在 | 将 TMS 超时当成查无运单，可能告知客户运单不存在，引发误判或重复处理 | 把上游超时 `504` 与已授权的查无记录 `404` 分开处理。向客户说明暂时无法查询，保留复查或人工接续路径 |
| 新旧退货政策共存 | 脚本确认旧版 `2025_Q4 / deprecated` 和现行版 `2026_Q1 / active` 的标记均存在 | 旧版被检索引用，会造成错误的退货承诺、拒绝或赔付 | 旧版原样归档，现行检索按状态、版本和权限过滤。历史订单适用的具体生效区间交售后政策负责人确认 |

**订单状态边界**。300 条订单中有 20 条 `order_status=CANCELLED`，取消是有效业务状态。误把取消单当成有效待履约订单，可能错误承诺发货或发起售后。以 OMS 状态和确定性业务规则核验可执行动作。

### 4.2 七项治理检查

| 检查项 | 实际核查结果 | 遗留问题与处置 |
| --- | --- | --- |
| 1. 完整性 | 9 个脚本必需文件均存在。行数为客户 100、商品 50、订单 300、物流 260、售后 50、历史工单 200、场景目录 30。客户、订单、物流、售后的行数均达到脚本门槛。商品有 3 条类目缺失 | 类目保留为空。其余字段的全量必填约束与覆盖范围待核对 |
| 2. 准确性 | 脚本识别 20 条取消订单和 1 条模拟超时标记。历史工单中退换货与物流追踪合计占 `64%`，达到脚本 `60%` 门槛 | 取消单按 OMS 状态流转。模拟标记用于验证超时分支。业务事实与上游源系统的一致性待联调 |
| 3. 时效性 | 脚本按时间戳文本比较发现 2 条物流更新早于订单创建。两份退货政策的版本和状态标记通过检查 | 对齐时区后复核倒挂记录。政策具体适用区间、TMS 更新 SLA 和实际刷新延迟待确认 |
| 4. 重复记录 | 脚本检出 2 条客户脏标记 | 待核验号码重复组数及涉及的客户 ID。保留原记录，不合并、不自动选择属主 |
| 5. 主外键关联 | 脚本校验五条路径均未发现悬空引用：订单到客户与商品、物流到订单、售后到订单与客户 | 脚本未检查主键唯一性、售后单与订单属主是否一致，或订单侧运单号与 TMS 运单是否一致，留待专项验证 |
| 6. 敏感 PII | 数据字典识别客户姓名、手机号为个人信息。探查脚本未验证脱敏 | 查看时最小化字段，对客展示手机号时脱敏，日志和评估样本避免写入完整手机号。待验证脱敏和日志输出 |
| 7. 访问权限 | Day 1 契约要求先认证再逐单核验属主。探查脚本未验证运行时授权或知识库访问范围 | 待测试跨客户读取拒绝、售后属主一致性、`403/404/504` 分流、SOP 的可见范围，以及大额退款由持证财务终审 |

本次探查和文档更新保持 `data/` 下的源文件只读。
