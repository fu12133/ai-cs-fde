# M5｜数据库设计与存储迁移

## 1. 设计范围与兼容性

本设计涵盖 SQLite MVP 的八张结构化表，以及 `data/knowledge/*.md` 的知识元数据。下文 DDL 是空库目标结构，用于设计验收和后续迁移评审。工程当前运行结构由课件 `SCHEMA_SQL` 建立。[课件数据库代码](../../starter/src/core/db.py)

| 项目 | 课件现状 | 目标设计 |
| --- | --- | --- |
| 参照完整性 | 声明主键，表间外键及其启用逻辑尚未纳入 `db.py` | 每个 SQLite 写连接启用 `PRAGMA foreign_keys = ON`，用标量外键维护关联，跨实体属主关系由复合外键保证 |
| 可选商品和类目 | `products.category_id` 和 `orders.product_id` 声明为 `NOT NULL`。空字符串仍可进入这些列 | 类目事实未知时保存 `NULL`，订单无法唯一关联商品时可省略 `product_id`。已知 ID 引用权威记录 |
| 工单关联 | 课件工单表有客户、可选订单及交接字段 | 追加可选 `after_sales_id`。同时关联订单与售后单时，校验两者属于同一订单与客户 |
| 初始化与重灌 | `reset()` 和重灌路径先删父表 | 在目标结构中按子表到父表清理可重置的测试库，按父表到子表加载。保留审计的环境不执行教具重灌 |

**数据约定**　业务 ID、时间和状态使用标量列。MVP 时间采用 ISO 8601 文本，比较事件时先解析和对齐时区。金额统一使用非负整数分，列名以 `_cents` 结尾，避免浮点取整。标记字段沿用文本 `true/false`，保留 `is_dirty`、`dirty_note`、`simulate_timeout` 的语义，未知标记不填默认值。手机号是可重复的身份核验字段。已识别的缺失类目从空字段映射为 `NULL`，物流异常时间保留原值。源数据只读。[冻结领域契约](../specs/m1-object-model.yaml) · [数据就绪度](../03_scenario_data/data_readiness.md)

## 2. 八张结构化表的完整 SQLite DDL

以下 SQL 面向空库。`PRAGMA foreign_keys` 在开启事务前执行，并应在每个新连接设置。复合外键由独立标量列组成。所有业务主键显式声明非空。SQLite 的列类型具有亲和性，金额存储层使用 `typeof(...) = 'integer'` 约束实际类型，业务入口还须校验输入为整数分。

```sql
PRAGMA foreign_keys = ON;

BEGIN;

CREATE TABLE customers (
    customer_id TEXT NOT NULL PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    tier TEXT NOT NULL,
    created_at TEXT NOT NULL,
    is_dirty TEXT NOT NULL CHECK (is_dirty IN ('true', 'false')),
    dirty_note TEXT
);

CREATE TABLE products (
    product_id TEXT NOT NULL PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT CHECK (category_id IS NULL OR length(trim(category_id)) > 0),
    price_cents INTEGER NOT NULL CHECK (typeof(price_cents) = 'integer' AND price_cents >= 0),
    is_customized TEXT NOT NULL CHECK (is_customized IN ('true', 'false')),
    is_perishable TEXT NOT NULL CHECK (is_perishable IN ('true', 'false')),
    status TEXT NOT NULL
);

CREATE TABLE orders (
    order_id TEXT NOT NULL PRIMARY KEY,
    customer_id TEXT NOT NULL,
    product_id TEXT,
    tracking_number TEXT,
    total_amount_cents INTEGER NOT NULL CHECK (typeof(total_amount_cents) = 'integer' AND total_amount_cents >= 0),
    order_status TEXT NOT NULL,
    signed_at TEXT,
    created_at TEXT NOT NULL,
    is_used TEXT NOT NULL CHECK (is_used IN ('true', 'false')),
    UNIQUE (order_id, customer_id),
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id) ON DELETE RESTRICT,
    FOREIGN KEY (product_id) REFERENCES products (product_id) ON DELETE RESTRICT
);

CREATE TABLE logistics (
    tracking_number TEXT NOT NULL PRIMARY KEY,
    order_id TEXT NOT NULL,
    carrier TEXT NOT NULL,
    logistics_status TEXT NOT NULL,
    current_node TEXT NOT NULL,
    estimated_delivery TEXT,
    updated_at TEXT NOT NULL,
    simulate_timeout TEXT NOT NULL CHECK (simulate_timeout IN ('true', 'false')),
    FOREIGN KEY (order_id) REFERENCES orders (order_id) ON DELETE RESTRICT
);

CREATE TABLE after_sales (
    after_sales_id TEXT NOT NULL PRIMARY KEY,
    order_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    tracking_number TEXT,
    refund_amount_cents INTEGER NOT NULL CHECK (typeof(refund_amount_cents) = 'integer' AND refund_amount_cents >= 0),
    current_status TEXT NOT NULL CHECK (current_status IN (
        'APPLIED', 'APPROVED', 'ITEM_SHIPPED', 'WAREHOUSE_RECEIVED',
        'STATUS_PENDING_APPROVAL', 'REFUND_AUTHORIZED', 'REFUNDED', 'REJECTED'
    )),
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (after_sales_id, customer_id),
    UNIQUE (after_sales_id, order_id, customer_id),
    FOREIGN KEY (order_id, customer_id)
        REFERENCES orders (order_id, customer_id) ON DELETE RESTRICT
);

CREATE TABLE service_tickets (
    ticket_id TEXT NOT NULL PRIMARY KEY,
    customer_id TEXT NOT NULL,
    order_id TEXT,
    after_sales_id TEXT,
    reason_code TEXT NOT NULL,
    skill_group TEXT NOT NULL,
    summary TEXT NOT NULL CHECK (length(trim(summary)) > 0),
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (customer_id)
        REFERENCES customers (customer_id) ON DELETE RESTRICT,
    FOREIGN KEY (order_id, customer_id)
        REFERENCES orders (order_id, customer_id) ON DELETE RESTRICT,
    FOREIGN KEY (after_sales_id, customer_id)
        REFERENCES after_sales (after_sales_id, customer_id) ON DELETE RESTRICT,
    FOREIGN KEY (after_sales_id, order_id, customer_id)
        REFERENCES after_sales (after_sales_id, order_id, customer_id) ON DELETE RESTRICT
);

CREATE TABLE approval_requests (
    approval_id TEXT NOT NULL PRIMARY KEY,
    gate_id TEXT NOT NULL,
    after_sales_id TEXT NOT NULL,
    order_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    refund_amount_cents INTEGER NOT NULL CHECK (typeof(refund_amount_cents) = 'integer' AND refund_amount_cents >= 0),
    approver_role_code TEXT NOT NULL,
    status TEXT NOT NULL,
    approved_by_employee_id TEXT,
    decision_note TEXT,
    created_at TEXT NOT NULL,
    decided_at TEXT,
    CHECK (
        gate_id <> 'DG-001'
        OR (refund_amount_cents >= 100000 AND approver_role_code = 'FINANCE_APPROVER')
    ),
    FOREIGN KEY (after_sales_id, order_id, customer_id)
        REFERENCES after_sales (after_sales_id, order_id, customer_id) ON DELETE RESTRICT
);

CREATE TABLE audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trace_id TEXT NOT NULL CHECK (length(trim(trace_id)) > 0),
    session_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    event_type TEXT NOT NULL,
    tool_name TEXT,
    customer_id TEXT,
    target_id TEXT,
    outcome TEXT NOT NULL,
    details_json TEXT NOT NULL,
    log_hash TEXT NOT NULL CHECK (length(trim(log_hash)) > 0),
    created_at TEXT NOT NULL
);

COMMIT;
```

### 2.1 约束与服务责任

- **属主与可选关联**。`after_sales` 通过 `(order_id, customer_id)` 关联订单。工单只填订单或只填售后单时，分别用二列外键校验同一属主。两者都填时，三列外键再验证售后单归属该订单。审批记录沿用同一组售后单、订单和客户标识。身份核验和调用授权仍由服务端负责。
- **售后和审批**。`after_sales.current_status` 的数据库约束限定合法状态集合。具体迁移、入库、可退余额及付款回执由授权事务按领域状态机校验。`approval_requests` 记录拟退款金额和签批证据。签批时再次核对金额、关联单据、当前状态、角色及有效工号。通过 `DG-001` 金额与角色约束仍须完成业务前置检查。
- **工单物理字段**。沿用课件的 `reason_code`、`skill_group`、`summary` 和 `status`。`summary` 为脱敏交接摘要。领域的 `ticket_type`、`ticket_status`、`resolution_summary` 与物理字段的映射需在实现前核对，`reason_code` 与 `ticket_type`、交接摘要与处理结果摘要分别保留语义。
- **运单语义**。`logistics.tracking_number` 为标量主键，`logistics.order_id` 是发货物流事实的关联键。订单侧运单号可用于交叉核对。售后侧 `tracking_number` 的来源和命名空间须先核实，暂保留为标量而不连发货运单外键。
- **审计完整性**。`trace_id` 用于串联事件，`customer_id` 和 `target_id` 记录可确认的业务标识。阻断或匿名事件可省略身份字段，`target_id` 可指向多种业务对象。`log_hash` 保存待复验的摘要。SQLite 目标 DDL 校验摘要非空，运行机制包括仅追加审计入口、独立校验、受控访问及脱敏。生产可评估带密钥的摘要与独立检查点，将密钥与业务数据库隔离。迁移时保留既有摘要和可复验的原始输入，不用重算覆盖历史摘要。

## 3. ER 关系与读写路径

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : owns
    PRODUCTS |o--o{ ORDERS : identifies
    ORDERS ||--o{ LOGISTICS : tracks
    ORDERS ||--o{ AFTER_SALES : originates
    CUSTOMERS ||--o{ AFTER_SALES : owns_via_order
    CUSTOMERS ||--o{ SERVICE_TICKETS : owns
    ORDERS |o--o{ SERVICE_TICKETS : references
    AFTER_SALES |o--o{ SERVICE_TICKETS : references
    AFTER_SALES ||--o{ APPROVAL_REQUESTS : requests
    AUDIT_LOGS {
        integer id PK
        string trace_id
        string target_id
        string log_hash
    }
```

- **交易查询**　从认证客户进入 `orders`，核验订单属主后按 `order_id` 查 `logistics` 或 `after_sales`。一笔订单可有多条运单或售后记录。商品引用可空。
- **工单与审批**　每张工单关联一名客户，可关联同一客户的订单或售后单。一张售后单可对应多条审批记录，业务流程须检查当前可处理请求并防止并发重复签批。
- **审计**　审计表独立保存事件，以 `trace_id` 聚合，保留安全事件和已归档业务的追溯能力。知识文档与索引片段的关联通过元数据，独立于八张事务表。

## 4. 高频查询索引

```sql
CREATE INDEX idx_orders_customer_created
    ON orders (customer_id, created_at DESC);

CREATE INDEX idx_logistics_order_updated
    ON logistics (order_id, updated_at DESC);

CREATE INDEX idx_after_sales_order_customer
    ON after_sales (order_id, customer_id);

CREATE INDEX idx_service_tickets_customer_created
    ON service_tickets (customer_id, created_at DESC);

CREATE INDEX idx_approval_requests_status_created
    ON approval_requests (status, created_at);

CREATE INDEX idx_audit_logs_trace
    ON audit_logs (trace_id);
```

| 索引起始列 | 查询用途 |
| --- | --- |
| `orders.customer_id` | 本人订单过滤及按时间倒序浏览 |
| `logistics.order_id` | 查授权订单的运单和最近轨迹 |
| `after_sales.order_id` | 按订单及属主复核售后事实 |
| `service_tickets.customer_id` | 查看授权客户工单 |
| `approval_requests.status` | 按状态读取审批队列并按时间排序 |
| `audit_logs.trace_id` | 查询同一请求的审计事件 |

用 `EXPLAIN QUERY PLAN` 核对实际查询。起始列已获复合索引覆盖时，无需重复建相同单列索引。实际执行计划和成本须结合数据量评估。

## 5. 非结构化知识与 YAML Frontmatter

`data/knowledge/*.md` 保留原文。读取 Frontmatter 后生成检索片段，片段继承原文版本、状态和有权访问的范围。

| 字段 | 类型与要求 | 用途 |
| --- | --- | --- |
| `doc_id` | 非空字符串，标识可追溯的文档版本 | 定位原文和引用来源 |
| `effective_version` | 非空字符串，如 `2026_Q1` | 检索过滤与版本审计。版本标签不代表具体起止日期 |
| `status` | 已知值为 `active`、`deprecated` | 区分现行检索与历史归档，缺失或冲突交业务负责人核对 |
| `replaced_by` | 可选字符串，指向替代文档的 `doc_id` | 保存政策替代链，校验目标存在并避免自引用或循环 |
| `title` | 可选展示字符串 | 呈现引用标题 |

以下示例摘录治理报告中的已确认元数据。原文件保留原有正文和其他字段。

```yaml
---
doc_id: POL-RET-2026Q1
effective_version: 2026_Q1
status: active
---
```

```yaml
---
doc_id: POL-RET-2025Q4
effective_version: 2025_Q4
status: deprecated
replaced_by: POL-RET-2026Q1
---
```

索引片段另带来源路径、片段定位和服务端登记的访问权限。现行退货检索先按 `2026_Q1`、`active` 和有权访问范围过滤，引用前复核版本及来源。旧版保留归档供授权复核。历史订单的政策适用区间由业务负责人确认，区间不明时交人工。[Frontmatter 与版本门禁](../03_scenario_data/data_readiness.md#32-退货政策-frontmatter-与检索门禁)

## 6. MVP 到生产的存储迁移

| 职责 | MVP | 生产目标 |
| --- | --- | --- |
| 交易、工单、审批与审计 | SQLite 保存交易副本和本地事务 | PostgreSQL 保存受控交易副本、本系统工单、审批和审计。订单、物流分别以 OMS、TMS 为事实源。按角色分离业务写入和审计追加权限 |
| 去重和缓存 | 依靠本地事务、请求键及服务端权限 | Redis 辅助缓存和幂等协调，持久化事务继续负责唯一性和最终结果。缓存键考虑租户、授权范围与版本 |
| 文档与检索 | Markdown 原文，按 Frontmatter 过滤的本地检索 | 保留原文档案，用 Qdrant 或 Milvus 建知识索引和元数据过滤。订单、工单、审批和审计的实时事实仍通过授权查询访问 |

1. **冻结与盘点**。记录源模式版本、文件校验值、行数及快照。在隔离的导入区检查缺字段、重复主键、孤儿引用、属主错配、时间戳与整数分。已确认的可选空字段转 `NULL`，疑点记录原值和原因，进入人工复核。保留重复号和预埋异常样本。
2. **建立 PostgreSQL 目标模式**。沿用业务 ID 和外键，将金额迁为非负整数分的 `BIGINT`。在语义明确时将文字布尔标记映射为 `BOOLEAN`，将带明确时区的时间解析为 `TIMESTAMPTZ`，保留异常原值及复核证据。核对自增审计序列、原有 `trace_id` 和历史摘要的复验方式。
3. **按依赖顺序导入并验真**。先装客户和商品，再装订单、物流及售后，随后装工单、审批和审计。延期或隔离记录单独对账。核对源与目标行数、金额、孤儿引用、属主关系、审批与审计链。有效数据通过约束后再进入服务。
4. **构建候选知识索引**。从原始 Markdown 构建独立索引，传入文档版本与授权元数据。对照本地检索验证现行政策召回、旧版零召回和条款可追溯性，再切换索引入口。Redis 缓存按权限与数据版本隔离，随变更同步失效。
5. **灰度切换和回退**。切流前对照授权查询、`403/404/504`、幂等、`DG-001` 和链路审计。确认快照及回放点，切换时同步增量并保证同一业务动作仅提交一次。发现对账或安全回归失败时停止继续切流。按已保留的回放点复核并接回旧路径，避免丢失切流后已确认的写入。

## 7. 设计验收

使用内存 SQLite 执行建表与索引 SQL，核对八表、外键、合法空值和整数分约束。用构造记录验证重复手机号可保留、跨客户关联和不一致的审批引用被拒绝、异常物流时间保留、审计摘要必须非空。迁移前再以授权的数据库副本执行全量盘点，核对财务审批、已支付回执和审计摘要的真实证据。
