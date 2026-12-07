# 01｜事实 / 假设 / 未知剥离表（Fact / Assumption / Unknown）

统计范围为课程模拟资料中的 200 条工单样本及 30 天日指标。两类工单的 64.0% 按条数计算。访谈 02 提到的 63.8% 是待核验线索，本表采用 CSV 实算值和日期范围。

| 编号 | 陈述内容 | 类型 | 证据位置 / 数据出处 | 验证状态 | 责任人与验证计划 |
| :--- | :--- | :---: | :--- | :---: | :--- |
| FA-001 | 200 条工单中，退换货 68 条（34.0%）、物流查询 60 条（30.0%），两类合计 128 条（64.0%）；订单查询 32 条（16.0%）、商品咨询 24 条（12.0%）、退款进度 16 条（8.0%）。 | `Fact` | data/business/customer_tickets.csv 的 category、ticket_id 与 created_at 列。200 个唯一工单 ID，类别无空值。类别占比 = 该类别条数 / 200，两类合计 = (68 + 60) / 200。样本日期为 2026-08-27 至 2026-11-24。 | `confirmed` | 客服数据团队 |
| FA-002 | 30 天日志的日均咨询量为 19,942.7 次，每天记录 100 名人工坐席，排队 91.0 秒、处理时长（AHT）405.2 秒、CSAT 85.1%。档案分别给出约 20,000 次/日及八步流程端到端 408 秒。 | `Fact` | data/business/business_metrics.csv 的 2026-10-26 至 2026-11-24 共 30 条日记录，对四个日指标等权平均。data/business/company_profile.md §1 提供约数，§3 提供 408 秒分步测时。 | `confirmed` | 客服主管与客服数据团队 |
| FA-003 | 运营副总提出上线即可替代 70% 一线客服人力。 | `Assumption` | data/business/customer_interviews.md 访谈 01「原话摘录」中的管理层预期。 | `pending_verification` | FDE 交付负责人。Day 5 按场景测覆盖率、合规独立解决率、转人工率和复核工时。灰度期间对照人工组记录净节省工时与峰值席位需求，由客服主管和管理层复核后再判断是否支持 70% 的人力预期。 |
| FA-004 | 使用已验证身份的实时只读查询与缺参追问，可减少物流查单的切屏次数及查询耗时。 | `Assumption` | data/business/company_profile.md §3–4 的系统查询用时与数据约束；data/business/customer_interviews.md 访谈 02–04 的操作、接口和权限线索。 | `pending_verification` | IT 负责人。Day 5 按已带单号、缺单号、身份歧义及 TMS 超时分层，对照人工路径的查询耗时、转人工率和结果正确率，并验证他人订单查询被拦截。 |
| FA-005 | 按政策有效期与适用范围过滤资料，再要求引用现行条款，可减少退货场景的错误解释。 | `Assumption` | data/business/company_profile.md §4 的政策版本现状；data/business/customer_interviews.md 访谈 02 的旧口径客诉线索。 | `pending_verification` | 客服主管。Day 5 用新旧版本冲突、相似条款、历史适用及类目例外样例验证废止政策召回、引用版本和答复准确性，逐例保留证据。 |
| FA-006 | CRM 重复手机号影响的订单占比与可可靠匹配的比例尚未量化，影响物流查询覆盖率。 | `Unknown` | data/business/company_profile.md §4 的 CRM 重复记录；data/business/customer_interviews.md 访谈 03 的重复绑定线索。 | `pending_verification` | 数据团队。数据就绪阶段按渠道抽样，统计重复绑定率、身份与订单匹配率和需人工核验的比例，确认最小匹配字段及回退条件。 |
| FA-007 | 实时接口可供试点使用的鉴权方式、峰值延迟与 TMS 504 率待确认，影响服务可用性和超时回退。 | `Unknown` | data/business/company_profile.md §4 的 OMS/TMS/WMS 现状；data/business/customer_interviews.md 访谈 03 的 T+1 数据和高峰 504 记录。 | `pending_verification` | IT 负责人。与交易及供应链研发核对实时接口清单和授权边界，在峰谷分别测延迟和 504 率，验证失败状态与查无记录分流，形成接口就绪结论。 |
| FA-008 | 现行政策对各类目的覆盖及 7 天期限的起算口径待确认，影响退货边界判断。 | `Unknown` | data/business/company_profile.md §4 的政策版本及 SKU 类目问题；data/business/customer_interviews.md 访谈 02–04 的现行口径、类目缺失和超期红线。 | `pending_verification` | 客服主管。与法务及风控核对权威条款、生效区间、类目例外、起算事件和时区，确认边界样例及缺字段时转人工的条件。 |
| FA-009 | 大额退款人工审批的签批岗位清单、响应时限和留痕字段待确认，影响试点转审与审计。 | `Unknown` | data/business/customer_interviews.md 访谈 02 与 04 的阈值表述和签批要求。 | `pending_verification` | 财务与风控负责人。在方案评审前核对有权签批角色、审批时限与留痕字段。用 99,999 分、100,000 分和缺少签批的案例验证边界与闸口。 |
| FA-010 | 风控访谈明确要求只查本人订单、超期或已使用商品不得自动通过、退款金额达到或超过 1,000 元必须人工审批。 | `Fact` | data/business/customer_interviews.md 访谈 04「原话摘录」的三条要求。访谈 02 用词为「超过」，试点采用风控给出的包含等值边界。 | `confirmed` | 法务与风控负责人 |

## 待客户确认的 Unknown 缺口

1. **身份匹配覆盖（FA-006）**　数据团队确认重复手机号及订单匹配覆盖，供物流场景划定人工核验边界。
2. **接口峰值能力（FA-007）**　IT 负责人确认实时接口的可用权限、峰值延迟和 504 率，供降级方案验收。
3. **政策适用与期限边界（FA-008）**　客服主管会同法务及风控确认起算事件、时区和类目例外，供退货规则测试。
4. **大额审批细则（FA-009）**　财务与风控负责人确认签批角色、时限和留痕字段，供人工闸口验收。
