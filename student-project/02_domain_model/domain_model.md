# 02｜核心领域对象模型（Domain Model · 4 聚合根）

## 1. 四个核心聚合根

模型为订单查询、物流查询和受控退货咨询提供共同业务边界。每个聚合根独立维护自己的数据和不变性。[结构化对象模型](../specs/m1-object-model.yaml)

| 聚合根 | 职责 | 主键 | 标量外键 | 核心字段 |
| --- | --- | --- | --- | --- |
| `Customer` | 客户主数据与身份核验的聚合根，提供订单和咨询关联使用的稳定客户标识。 | `customer_id` | 无 | `name: string`、`phone: string` |
| `Order` | OMS 订单只读事实的聚合根，为授权订单查询和物流关联提供订单标识、金额、状态及必要商品引用。 | `order_id` | `customer_id: string`、`product_id: string?` | `total_amount_cents: integer`、`order_status: string` |
| `AfterSalesOrder` | 售后单聚合根，归集本人订单的售后业务事实、当前状态和退款金额，并承接后续生命周期约束。 | `after_sales_id` | `customer_id: string`、`order_id: string` | `refund_amount_cents: integer`、`current_status: string` |
| `ServiceTicket` | 客服工单聚合根，记录咨询类型、人工交接和复核处理结果，可关联订单和售后单。 | `ticket_id` | `customer_id: string`、`order_id: string?`、`after_sales_id: string?` | `ticket_type: string`、`ticket_status: string`、`created_at: string`、`resolution_summary: string?` |

`string` 表示必填字符串，`string?` 表示可选字符串。引用有值时只保存单个 ID。

## 2. 六组核心关系

1. **Customer → Order（1:N）**　每笔订单使用 `customer_id` 指向一个客户。提供订单、物流详情前校验订单属主。
2. **Customer → AfterSalesOrder（1:N）**　售后单使用 `customer_id` 标明归属，该客户须与关联订单的属主一致。
3. **Order → AfterSalesOrder（1:N）**　每张售后单使用 `order_id` 指向一笔原订单，售后状态由售后单维护。
4. **Customer → ServiceTicket（1:N）**　工单使用 `customer_id` 关联咨询客户，普通政策咨询可在缺少订单线索时建档。
5. **Order / AfterSalesOrder → ServiceTicket（各 1:N，可选关联）**　工单按需记录 `order_id`、`after_sales_id`。两项同时存在时，售后单须指向同一订单，两者均须属于工单客户。
6. **Order → 商品与运单源数据**　单一商品可用时记录可选 `product_id`。多商品明细留在 OMS，一笔订单的零至多张运单按 `order_id` 到 TMS 查询。商品和运单保留各自的数据边界。

## 3. 业务不变性

### Customer

- customer_id 为唯一、稳定的客户主键。重复手机号必须结合已认证身份或人工复核确认客户。
- 手机号用于必要的身份核验，对客显示时必须脱敏。

### Order

- 每笔订单必须关联一个有效的客户 ID。读取详情前逐单校验已认证客户与订单属主。
- 订单状态和金额以 OMS 为准，客服助手只读。total_amount_cents 为非负整数分。
- 仅在订单能唯一关联商品时记录 product_id，多商品明细留在 OMS，运单按 order_id 向 TMS 查询。

### AfterSalesOrder

- 售后单必须引用已有订单，customer_id 必须与该订单属主一致。
- refund_amount_cents 为非负整数分，且不得超过该单可退余额。
- refund_amount_cents >= 100000 时强制进入 DG-001，必须由持证 FINANCE_APPROVER 终审。
- 满足适用的实物签收及仓库入库等业务前置条件，并取得必要审批后，才允许后续退款。

### ServiceTicket

- 工单必须关联客户。填写订单或售后单 ID 时，关联对象须属于同一客户，两项同时存在时售后单须归属该订单。
- 处理摘要只保留交接与复核所需信息，手机号等个人信息须脱敏。
- 工单处理结论不授予退款审批权限，售后审批仍遵循对应决策闸口。

## 4. 存储边界与金额精度

- 聚合间通过字符串 ID 关联。禁止在客户中嵌入订单列表、在订单中嵌入售后单或运单对象。按需查询源数据可以避免副本不一致，并在聚合边界单独做鉴权。
- 订单总额和退款额统一使用非负整数分 `total_amount_cents`、`refund_amount_cents`。计算和审批阈值直接在整数分口径下比较，避免十进制金额转为浮点后出现舍入误差。大额闸口比较 `refund_amount_cents >= 100000`。
- `AfterSalesOrder.current_status` 是后续售后 FSM 的状态字段；状态集合、迁移条件和允许操作在下一步定义。
