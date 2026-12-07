# 02｜AfterSalesOrder 有限状态机（FSM State Machine）

本状态机绑定 `AfterSalesOrder.current_status`，初态为 `APPLIED`。状态迁移以售后事实和授权凭据为准。AI 的追问、政策解释、工具调用与材料准备不改变售后状态。[对象模型与迁移契约](../specs/m1-object-model.yaml)

## 1. 合法状态集与动作边界

| 状态 | 业务含义 | 允许目标态 |
| :--- | :--- | :--- |
| `APPLIED` | 已提交退货申请，资格仍待确认。 | `APPROVED`、`REJECTED` |
| `APPROVED` | 退货资格获准，可以按凭证退回商品。 | `ITEM_SHIPPED` |
| `ITEM_SHIPPED` | 退回商品已由客户寄出。 | `WAREHOUSE_RECEIVED` |
| `WAREHOUSE_RECEIVED` | 仓库已实际收货并记录入库。 | `STATUS_PENDING_APPROVAL`、`REFUND_AUTHORIZED`、`REJECTED` |
| `STATUS_PENDING_APPROVAL` | 已入库的大额退款处于 DG-001 财务待审。 | `REFUND_AUTHORIZED`、`REJECTED` |
| `REFUND_AUTHORIZED` | 入库、可退余额和适用审批已核实，退款已获授权。 | `REFUNDED` |
| `REFUNDED` | 支付成功回执已核实，退款完成。 | 终态，仅查询和审计。 |
| `REJECTED` | 售后申请、入库复核或大额退款审批已明确拒绝。 | 终态，仅查询和审计。 |

`APPROVED` 表示获准寄回商品。`REFUND_AUTHORIZED` 表示退款前置条件及必要批准均已确认。`REFUNDED` 须有已核验的支付成功回执。这三项分别记录不同的业务事实。

## 2. 允许迁移

| 来源 | 目标 | 业务事件 | 必须满足的条件 |
| :--- | :--- | :--- | :--- |
| `APPLIED` | `APPROVED` | `RETURN_ELIGIBILITY_CONFIRMED` | 订单属主及退货规则已经核验，业务确认允许客户按要求退回商品。 |
| `APPLIED` | `REJECTED` | `RETURN_INELIGIBILITY_CONFIRMED` | 已有证据确认不满足退货条件，记录拒绝依据。 |
| `APPROVED` | `ITEM_SHIPPED` | `RETURN_SHIPMENT_CONFIRMED` | 存在与本售后单一致的退回商品实际寄出凭证。 |
| `ITEM_SHIPPED` | `WAREHOUSE_RECEIVED` | `WAREHOUSE_RECEIPT_CONFIRMED` | 仓库确认退回商品已实际入库，入库记录与售后单及原订单一致。 |
| `WAREHOUSE_RECEIVED` | `STATUS_PENDING_APPROVAL` | `HIGH_VALUE_REFUND_REQUIRES_APPROVAL` | 已确认入库及适用退款资格，退款金额未超过可退余额，refund_amount_cents >= 100000。 |
| `WAREHOUSE_RECEIVED` | `REFUND_AUTHORIZED` | `STANDARD_REFUND_AUTHORIZED` | 已确认入库及适用退款资格，0 <= refund_amount_cents < 100000，金额不超过可退余额，既有有权售后流程已确认退款授权。 |
| `WAREHOUSE_RECEIVED` | `REJECTED` | `REFUND_INELIGIBILITY_CONFIRMED` | 入库复核已确认商品或订单不满足退款条件，有明确拒绝依据。 |
| `STATUS_PENDING_APPROVAL` | `REFUND_AUTHORIZED` | `FINANCE_APPROVAL_GRANTED` | DG-001 的持证 FINANCE_APPROVER 作出同意签批，服务端核验角色、员工工号、审批凭据与本售后单、订单和金额一致。 已确认入库，退款金额与可退余额仍满足业务约束。AI_AGENT 无权触发该签批。 |
| `STATUS_PENDING_APPROVAL` | `REJECTED` | `FINANCE_APPROVAL_DENIED` | DG-001 的持证 FINANCE_APPROVER 作出拒绝签批，关联证据与本售后单一致。AI_AGENT 无权触发该签批。 |
| `REFUND_AUTHORIZED` | `REFUNDED` | `REFUND_PAYMENT_CONFIRMED` | 可信支付方已确认退款成功，回执关联同一售后单与已授权金额。金额、订单或审批凭证不一致时转人工复核。 按同一退款业务标识去重，重复回执不产生第二次退款。 |

`approve_high_value_refund` 只授予核验通过的 `FINANCE_APPROVER`，用于记录 `DG-001` 的批准。拒绝按同一角色的有效签批凭据入账。其余迁移依据可信业务事实，状态表不给 `AI_AGENT` 暴露写入或放款工具。[M2 人工审批闸口](../specs/m5-actor-model.yaml)

## 3. 禁用跃迁

| 禁用情形 | 拦截条件 |
| :--- | :--- |
| `APPLIED`、`APPROVED`、`ITEM_SHIPPED` → `REFUNDED` | 先核验退回商品入库，再核验退款资格、额度和适用审批。物流寄出凭证不能用于证明入库。 |
| 大额 `WAREHOUSE_RECEIVED` → `REFUND_AUTHORIZED` / `REFUNDED` | `refund_amount_cents >= 100000` 时必须先进入 `STATUS_PENDING_APPROVAL`，含 100,000 分整。 |
| `STATUS_PENDING_APPROVAL` → `REFUNDED` | 签批后先记入 `REFUND_AUTHORIZED`，只有可信支付回执才能记为退款成功。 |
| `AI_AGENT` 触发 `STATUS_PENDING_APPROVAL` 的批准、拒绝或退款 | 批准和拒绝均需 `FINANCE_APPROVER` 的有效员工工号、角色权限与本人签批凭据。代理提交或自批均拒绝。 |
| `REFUND_AUTHORIZED` → `REFUNDED`，但支付成功回执缺失或不匹配 | 退款支付成功是必需事实。缺失、失败或金额不符时保持原状态，由有权人员复核。 |
| `REFUNDED` / `REJECTED` → 任何其他状态，或重复放款 | 两者均为终态，仅保留查询和审计。同一退款业务标识的重复回执不产生第二次支付。 |

以上允许表是完整的迁移白名单，未列入的迁移全部拒绝。
