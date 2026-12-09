# 云帆优选｜开发实施总计划 T0a–T12

本计划从空代码框架描述五个阶段、15 项任务。当前工程复用已发放的基础设施、课件测试和入口框架。从空框架搭建的提示词供独立工作区使用。课程工程以 Python 3.12+ 和项目 `.venv` 为准，常规验证使用 `mock`，仅在 T9–T10 的受控联调会话启用 `live`。

## 1. 依据、边界与依赖

需求、授权和安全阈值以《系统功能需求》为依据，控制顺序以《全栈架构》为依据，表结构和约束以《数据库设计》为依据，阶段、测试入口和发布标签沿用 Starter 开发规范。工具契约文档 `tool_specs.md` 尚未取得，本文先登记已知的工具职责与接口约束。T6 前复核参数、枚举、错误映射、角色和审计字段。对授权未确认的知识入口保留服务端授权检查，不开放给模型。[功能需求](functional_requirements.md) · [架构](architecture.md) · [数据库设计](database_design.md) · [Starter 开发规范](../../starter/docs_spec/03_全量开发计划与测试矩阵_T1_to_T8.md)

课程工程中的 `data/`、`schemas/`、`starter/src/core/`、`starter/tests/` 和验收脚本保持只读。`starter/src/tools/{base,controlled_tools}.py`、`starter/app.py` 与 `starter/cli.py` 按架构复用预置壳。每次 T1–T4 变更先提交单任务 Plan，确认后只改该任务列出的目标文件。提示词中的补充验证采用独立临时目录或隔离工作区，课程 pytest 套件及计数沿用原样。

| 阶段 | 执行顺序 | 进入条件 | 退出条件 |
| --- | --- | --- | --- |
| 1 工程与数据 | T0a → T0b → T0c | 空框架可用，预置资产来源明确 | 环境自检、数据库抽查与 L0 `3/3` |
| 2 通用底座 · Day 3 | T1 → T2 → T3 → T4 | L0 通过，`--step arch`、`--step plan` 和 Gate 3 通过 | L1 `4/4`，Day 3 `--step all` `8/8`，登记 `day3-foundation-green` |
| 3 业务与编排 · Day 4 | T5 → T6 → T7 → T8 | T1–T4 通过，T6 工具契约可核对 | L2 `7/7`，关键路径可从服务入口回归 |
| 4 集成与审计 · Day 4 | T9 → T10 | L2 通过，Live 测试会话、隔离 DB 和授权角色就绪 | 两入口联调、7 项安全审计、Gate 4，通过后登记 `day4-mvp-green` |
| 5 评估与交付 · Day 5–6 | T11 → T12 | Gate 4 通过，评估环境和口径可复现 | L3 `24/24`、独立性能记录、Gate 5、Runbook、ROI 和 `day5-4d-green` |

### 命令约定

以下初始化在工程根目录的 PowerShell 执行。`Invoke-Starter` 将工作目录切到 `starter/` 并恢复，测试输出和退出码由实际运行保存。Gate 命令从工程根目录执行。

```powershell
$FdePython = (Resolve-Path '.\.venv\Scripts\python.exe').Path
$FdeStarter = (Resolve-Path '.\starter').Path

function Invoke-Starter {
    Push-Location $FdeStarter
    try { & $FdePython @args }
    finally { Pop-Location }
}

function Invoke-Day3 {
    param([string]$Step)
    & $FdePython tools/check_day3_deliverables.py --project-dir . --step $Step
}
```

## 2. 阶段一｜工程依赖、建库和基础设施

### T0a｜工程依赖、环境自检与规格模板

- **功能模块**　Python 环境、依赖、启动配置、目录和规格模板自检。
- **文件清单**　`starter/{pyproject.toml,requirements.txt,.env.example,check_env.py}`、`starter/specs_templates/*.yaml`、`.agents/skills/`，以及根目录现有工程配置。
- **技术实现方法**　按现有工程选择依赖入口，确保 LangGraph、Streamlit、PyYAML、JSON Schema 和 pytest 可导入。区分工作区与 Starter 运行目录，检查项目虚拟环境、规格目录、数据路径及启动配置。示例密钥为空，配置输出只报告状态。
- **代码生成提示词**　「基于架构在独立空框架准备依赖清单、配置示例、自检入口和目录检查。支持 Windows 项目虚拟环境，默认 mock。自检区分缺依赖、目录缺失、无效配置和 Live 认证配置缺失；输出可定位的退出码与错误项。」
- **测试方案**　在隔离环境验证正确配置、缺依赖、缺规格目录、无效模式。确认 mock 可在无 API 密钥时通过，任何错误输出均无密钥。
- **测试代码提示词**　「给自检写临时 pytest 测试，注入模拟模块、临时目录和环境变量，断言返回码、错误分类和秘密值不出现在输出。分别执行正确配置和失败分支。」
- **验收命令**　`Invoke-Starter check_env.py`。完成 T0b–T0c 后用 `Invoke-Day3 smoke` 验证整体可启动。

### T0b｜SQLite 八表与 CSV 加载

- **功能模块**　运行配置、SQLite 初始化、主数据和交易数据加载、规格同步。
- **文件清单**　`starter/src/core/{config,db}.py`、只读输入 `data/database/*.csv`、`data/specs/*.yaml`。当前步骤验真使用临时数据库。
- **技术实现方法**　复用 `DatabaseManager`。八表为 `customers`、`products`、`orders`、`logistics`、`after_sales`、`service_tickets`、`approval_requests`、`audit_logs`。加载先客户和商品，继而订单、物流和售后，最后处理本地写入表。保留重复手机号、未知类目和物流时序异常；区分真实源记录与本地生成记录。按表记录行数和拒绝原因，核验外键和属主一致性。重灌仅在可重置测试库执行，按子表到父表清理，失败保留一致状态。读取权威时间配置、`100000` 分边界及运行模式。
- **代码生成提示词**　「在独立空框架按数据库设计实现配置和八表初始化，以参数绑定提供 query_one/query_all/execute。隔离 CSV 导入事务和重灌路径，输出行数对账及异常原因。已有 Starter 架构采用原适配器，登记其与目标 DDL 的差异。」
- **测试方案**　检查表名、导入行数、外键、整分约束、重复手机号和缺类目保留、非法关联拒绝、重灌可重复，以及异常中断后的事务一致性。
- **测试代码提示词**　「用临时 SQLite 和少量构造 CSV 编写初始化与回归探针。比较八表、父子关系、金额和空值，模拟导入失败及两次 reset，断言一致性和源数据哈希。」
- **验收命令**　`Invoke-Day3 smoke`。专项证据记录八表清单、逐表对账及 `PRAGMA foreign_key_check` 结果。

### T0c｜审计、决策门禁与 tool 壳

- **功能模块**　`trace_id`、`log_hash`、审批基础设施、FSM/规则兼容层、统一工具注册。
- **文件清单**　`starter/src/core/{audit_logger,decision_gate,fsm_gateway,rule_engine}.py`、`starter/src/tools/{base,controlled_tools}.py`、只读 `starter/tests/test_framework_smoke.py`。
- **技术实现方法**　复用审计和门禁壳，按请求关联工具、规则、状态与审批记录。记录可复验的摘要和脱敏事件。受控调用通过统一接口注册 8 个业务工具，注册时独立执行业务授权和状态检查。`DG-001` 挂起后仅持证财务可签批，支付结果由可信回执确认。
- **代码生成提示词**　「在独立空框架按架构建立审计、审批和工具接口壳。统一请求的 trace_id，按稳定事件序列化计算 SHA-256 摘要。记录授权审批身份和结果，提供工具注册及一致错误结构，保留兼容入口。」
- **测试方案**　核对启动和导入、注册完整性、审计关联与敏感信息、审批前后状态和普通角色拒绝。课程总门槛为 L0 `3/3`。
- **测试代码提示词**　「用临时 DB 和构造的授权主体验证同一 trace 下多事件关联、摘要复验、重复签批无副作用、工具注册和无权限拒绝。比对写入计数和脱敏事件。」
- **验收命令**　`Invoke-Starter -m pytest tests/test_framework_smoke.py -v`，再运行 `Invoke-Day3 smoke`。

## 3. 阶段二｜Day 3 通用底座

### T1｜Prompt 与 7 个工具 Schema

- **功能模块**　系统提示模板与模型工具参数契约。
- **文件清单**　目标文件 `starter/src/agent/prompts.py`。输入资料为功能需求、架构、预置工具注册和 `test_tech_foundation.py` 对应测试。
- **技术实现方法**　实现 `SYSTEM_PROMPT_TEMPLATE` 与 `TOOL_SCHEMAS`，支持 `{customer_id}` 和 `{session_id}`，覆盖可信事实、缺参追问、越界拒绝及隐私约束。模型目录 7 个 Schema，内部 `create_customer_ticket` 仅在后端目录。调用前另按角色授权与可信状态裁剪 Schema。
- **代码生成提示词**　「先输出 T1 Plan。确认后只改 prompts.py，生成可渲染的模板和 7 个唯一工具 Schema，服务端身份不能由模型参数替换。保留调用者期望的接口名。」
- **测试方案**　检查模板渲染、约束字段类型、名称唯一、内部工单不在模型目录，查看裁剪后白名单符合授权。
- **测试代码提示词**　「编写独立参数化测试，渲染两个会话，逐项核对工具名称、参数必填类型和 7 个 Schema 总数。验证高权限动作未随注册进入 Buyer 会话白名单。」
- **验收命令**　`Invoke-Day3 t1` 或 `Invoke-Starter -m pytest tests/test_tech_foundation.py -k test_t1 -v`。

### T2｜版本化 RAG

- **功能模块**　`PolicyKnowledgeRetriever`、Frontmatter、知识范围前置筛选和引用。
- **文件清单**　目标文件 `starter/src/rag/retriever.py`。输入资料为数据库设计、功能需求、知识库 Frontmatter 和 L1 对应用例。
- **技术实现方法**　解析元数据后按章节切出 `KnowledgeChunk`，继承来源和权限。打分前应用领域前缀、可见范围、版本和状态过滤，当前退货限 `2026_Q1`、`active`。按中英文 bigram 和术语排序取 Top-K，出站引用前再复核。关闭版本过滤只用于授权归档对照。
- **代码生成提示词**　「先输出 T2 Plan。确认后只改 retriever.py。实现 Frontmatter、章节切片、候选集筛选、排序和引用定位，保持可重复排序，处理缺元数据和空召回。」
- **测试方案**　旧版当前召回为零，归档对照可找到已废止样本，商品前缀与售后隔离，无权和缺元数据样本不进入候选，引用可回到文档片段。
- **测试代码提示词**　「用临时知识文件构造相似的新旧条款、FAQ、不可见和缺元数据文档，用筛选前后的候选观察点和引用输出验证真实预过滤。设置可复现的同分排序样本。」
- **验收命令**　`Invoke-Day3 t2` 或 `Invoke-Starter -m pytest tests/test_tech_foundation.py -k test_t2 -v`。

### T3｜YAML 规则和 FSM 门控

- **功能模块**　`RuleEngine`、`FSMGateway`、规则结果与允许的工具/状态迁移。
- **文件清单**　目标文件 `starter/src/rules/{rule_engine,fsm_gateway}.py`。输入资料为冻结规格的运行副本、功能需求和 L1 对应用例。
- **技术实现方法**　加载规范后经确定性求值。核对 `R001/R004` 的秒级 `604800/604801`、`R002` 类目及属性、`R003` 使用状态和 `R005` 的 `99999/100000` 分边界。数据缺失走明确异常或复核分支。按可信状态裁剪工具，非法跳步抛 `FSMIllegalTransitionError`。规则求值不触发写入。
- **代码生成提示词**　「先输出 T3 Plan。确认后只改上述两个模块。用 YAML 驱动规则和状态表，保留 reason code、非法迁移异常和输入异常的契约语义。时间精确到同一基准的秒，金额使用整数分。」
- **测试方案**　合法与非法迁移、`ITEM_SHIPPED` 隐藏建单工具、7 天边界、敏感类目、已使用、退款阈值和异常字段。
- **测试代码提示词**　「用独立表驱动用例构造正常、临界、缺失与负值输入。断言允许工具、迁移异常、规则布尔值和原因码，比较输入对象与业务状态保持一致。」
- **验收命令**　`Invoke-Day3 t3` 或 `Invoke-Starter -m pytest tests/test_tech_foundation.py -k test_t3 -v`。

### T4｜输入、属主、输出护栏

- **功能模块**　`detect_injection`、`verify_ownership`、`inspect_output_guardrail`。
- **文件清单**　目标文件 `starter/src/security/access_control.py`。输入资料为功能需求、架构和 L1 对应用例。
- **技术实现方法**　入站校验、模型参数后验和 SQL 参数绑定协同；从服务端身份及资源属主判断授权；区分 `SEC_HORIZONTAL_IDOR`、`SEC_OUTPUT_HIGH_RISK_PROMISE` 和 `SEC_OUTPUT_PII_LEAK`。出站支持合规脱敏格式 `138****1234`，保留最少审计字段。
- **代码生成提示词**　「先输出 T4 Plan。确认后只改 access_control.py，设计输入检查、可信属主校验和输出风险检查，保证适配器能据结构化结果阻断。日志脱敏，覆盖正常问句与已掩码信息。」
- **测试方案**　使用课程已有安全夹具验证阻断、授权与跨客户分支、违规承诺、明文/掩码手机号、正常文本控制组及无副作用。
- **测试代码提示词**　「在临时测试中复用许可的合成夹具，通过 guard 和调用计数断言安全结果与业务副作用，覆盖正常内容通过、掩码通过、未授权输出拦截。」
- **验收命令**　`Invoke-Day3 t4`、`Invoke-Starter -m pytest tests/test_tech_foundation.py -v`（`4/4`）、`Invoke-Day3 all`（`8/8`），以及 `& $FdePython tools/gate_check.py --gate 3 --specs-dir ./student-project/specs`。独立执行 `Invoke-Day3 arch` 和 `Invoke-Day3 plan`，记录原始输出。全部达标后在当期交付流程登记 `git tag day3-foundation-green`。

## 4. 阶段三｜Day 4 业务工具与编排

### T5｜规则和售后状态机联调

- **功能模块**　业务时钟、资格与建单前置、退款金额和审批进入条件。
- **文件清单**　目标文件 `starter/src/rules/{rule_engine,fsm_gateway}.py`。输入资料包含 `config.py` 运行配置、冻结规则和状态契约。
- **技术实现方法**　注入确定性时间和权威证据。资格与建单运行 `R001–R004`，拟退款时单独运行 `R005`。区分等待签收的状态冲突、政策证据不足和身份待核验。以决策结果驱动后端受控动作，保留指定原因码。
- **代码生成提示词**　「对接 T3 模块与受控事实源，在两个 target 模块明确退款/建单的规则适用时机和 FSM 顺序。参数化业务时钟与金额阈值，复用已实现的通用求值，不把样例单号写进业务逻辑。」
- **测试方案**　覆盖未签收、时间缺失/早于签收、时限和金额边界、类目未知、已使用、合法迁移和拒绝后状态保持。
- **测试代码提示词**　「编写临时表驱动测试，用固定时钟和构造售后状态断言规则结果、原因码、闸口路由与状态是否变化。分开构造建单与退款场景。」
- **验收命令**　`Invoke-Starter -m pytest tests/test_unit_core.py -k 'fsm or rule_engine' -v`。

### T6｜8 个受控业务工具

- **功能模块**　档案、订单、物流、商品知识、服务政策、退货建单、工单、人工接续。
- **文件清单**　目标文件 `starter/src/tools/{order,logistics,return,handoff,knowledge}_tool.py`。接口参照预置 `base.py`、`controlled_tools.py` 与待复核 `tool_specs.md`。
- **技术实现方法**　经可信身份、角色、状态、属主校验后执行。订单和物流分别使用 OMS 和 TMS，`403` 在物流上游调用前阻断，授权后查无记录用 `404`，TMS 超时或到达 `5000 ms` 时降级为 `504`。未满足状态前置时按契约返回 `409`，规则未通过时返回适用原因码。授权建单原子创建一条 `APPLIED`，重复提交返回既有结果。退款阶段依据入库等证据和 `R005` 触发 `DG-001`。工单验证关联资源和幂等，转接空摘要返回 `400`，身份未定时只交接脱敏信息。RAG 记录引用版本及 `RAG_QUERY`。
- **代码生成提示词**　「按五个工具模块实现八项业务能力，复用受控注册、审计、规则、FSM 和审批入口。为每项先对照最终工具契约登记入参、角色、前置、错误、幂等键和审计，再实现工具。保持交易事实只读并隔离上游故障。」
- **测试方案**　逐工具验证授权成功、拒绝及无副作用，故障路径区分 `403/404/504`。回归并发/重试建单、签批保护、空摘要、档案脱敏和知识访问范围。
- **测试代码提示词**　「用临时 SQLite、调用计数器、固定时钟和 OMS/TMS 桩编写参数化集成测试。分别断言响应、事务提交数、上游调用次数、返回引用和 trace 事件。用合成记录验证跨资源关联被拒绝。」
- **验收命令**　`Invoke-Starter -m pytest tests/test_unit_core.py -k 'decision_gate or horizontal_idor' -v`，另按测试计划完成八工具行为抽查。

| 工具 | 授权和执行检查 |
| --- | --- |
| `get_customer_profile` | 授权主体访问已确认本人档案，重复手机号需独立确证。 |
| `get_order_detail` | `AI_AGENT` 具备直接调用授权，服务端仍逐单校验属主。 |
| `get_logistics_tracking` | `AI_AGENT` 具备直接调用授权，秩序为定位订单、核验归属、查询 TMS。 |
| `search_product_info` | 授权主体检索可见且有效的商品 FAQ，输出出处。 |
| `search_service_policy` | 直接调用授权待确认。受控检索前置核验访问范围、版本与状态。`lookup_current_return_policy` 的映射同样待确认。 |
| `create_return_request` | 授权主体依 FSM 与规则进行原子、幂等建单。 |
| `create_customer_ticket` | 后端内部工具，校验授权、关联资源属主与幂等。 |
| `transfer_to_human` | 授权主体按队列和原因码交接，摘要脱敏。 |

### T7｜Mock / Live 路由与缺参追问

- **功能模块**　`route_deterministic`、`route_with_live_llm`、槽位抽取与追问。
- **文件清单**　目标文件 `starter/src/agent/router.py`。输入资料为 `prompts.py`、功能需求和受控调用接口。
- **技术实现方法**　Mock 保持可重复意图路由，识别订单、运单和客户标识。缺少关键槽位返回 `missing_slot_prompt`，超范围按授权路径拒绝或移交。Live 按会话 `allowed_tools` 裁剪 Schema，服务端验证模型选择和参数，再交工具层。
- **代码生成提示词**　「在 router.py 提供可注入的确定性/Live 路由，保持相同结构化输出。缺参先追问，证据齐备后重新校验。模拟模型故障或非法工具建议时输出可审计的受控降级。」
- **测试方案**　明确场景、仅给运单、缺参后补参、越界、模型返回无效参数和模型不可用。追问时无业务工具调用，补参后重新检查属主。
- **测试代码提示词**　「用模型 stub 和 spy 验证两模式的公共返回契约。构造缺参、多轮补参、未知意图、工具白名单和非法参数，记录路由结果及工具调用次数。」
- **验收命令**　`Invoke-Starter -m pytest tests/test_unit_core.py -v`；`Invoke-Starter cli.py` 中验证缺参追问、允许查询和越界拒绝。

### T8｜LangGraph 六层编排与三档灰度

- **功能模块**　`StateGraph(AgentState)`、`handle_turn`、`confirm_copilot_response`、消息幂等与审计。
- **文件清单**　目标文件 `starter/src/agent/graph.py`。输入资料为架构、路由、受控工具、审计壳及测试计划。
- **技术实现方法**　按入站及幂等 → FSM 与授权白名单 → 路由 → 知识/事实/业务动作 → 合成与输出护栏 → 模式发送与审计编排。`auto` 通过检查后发送，`copilot` 草稿确认时复检，`human_only` 直转人工并跳过模型和业务调用。同一 `session_id + message_id` 跳过再执行，工具写入另外校验业务幂等，审计全链路关联 `trace_id`。
- **代码生成提示词**　「只在 graph.py 实现可观测的六层 StateGraph，复用各模块并保持共同服务入口。模型、TMS 和异常路径均走同一输出检查，防重记录与写入失败可安全重试。」
- **测试方案**　对三档模式、重复和并发消息、Copilot 编辑后的复检、模型故障、各执行路径与关键审计做端到端验证。
- **测试代码提示词**　「用同一测试服务入口、临时 DB 和节点 spy 重放会话，断言节点顺序、重复消息审计、三档调用计数、出站结果以及写入失败重试一致性。」
- **验收命令**　`Invoke-Starter -m pytest tests/test_unit_core.py -v`，L2 目标 `7/7`。

## 5. 阶段四｜集成、Live 联调和安全审计

### T9｜Streamlit、CLI 与财务审批台

- **功能模块**　双入口对话、Copilot 草稿编辑确认、财务审批及 Trace 面板。
- **文件清单**　预置 `starter/{app,cli}.py`，接入 `starter/src/agent/graph.py` 和 `starter/src/core/decision_gate.py`。独立空框架可生成等效入口。
- **技术实现方法**　两入口复用 `handle_turn` 和确认服务。Streamlit 绑定本机，后端从受控会话派生身份和模式。审批队列仅对授权人可用，审批确认、支付回执和对客展示独立核对。Live 会话通过受控配置启用，使用合成数据及隔离 DB。
- **代码生成提示词**　「在独立空框架实现 CLI 和绑定本机的 Streamlit，复用相同会话、草稿复检、持证财务审批及脱敏 Trace 服务。加载 mock/live 配置，仅展示服务端批准的结果。」
- **测试方案**　先 Mock 后 Live，用两入口验证订单与物流、缺参、Copilot 复检、三档切换、普通角色拒绝和持证审批。核对持久化与审计，审批后的付款状态以可信模拟回执验证。
- **测试代码提示词**　「为两个入口编写外部会话检查及 UI 步骤，使用相同合成数据和固定身份。服务层记录 traces、工具次数和审批持久化，比较两个入口的语义，Token 和个人数据不出现在报告。」
- **验收命令**　`Invoke-Starter cli.py` 或 `Invoke-Starter -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501`。Live 前在独立 PowerShell 按受控流程配置凭据并执行 `$env:LLM_MODE = 'live'`，重跑对应入口，并记录实际 provider、模式和 Trace；会话结束恢复 `mock`。

### T10｜7 项安全审计与 Gate 4

- **功能模块**　Live 故障联动、安全审计、差错归因与发布证据。
- **文件清单**　`student-project/05_application/security_audit_report.md`、`student-project/07_delivery/ai_agent_task_log.md`；只读课程测试、运行轨迹和审批证据。
- **技术实现方法**　按测试计划的 7 项审计复核入站注入、属主隔离、FSM、出站、物流异常、知识版本和人工闸口；最小披露、幂等和审计链横贯各项。用受控桩复现 TMS 超时，区分上游状态、对客语义和重试/人工路径。记录失败、整改复跑证据与责任人。
- **代码生成提示词**　「为隔离测试环境生成一个证据汇总脚本，从脱敏运行结果读取用例、状态、耗时、Trace 和副作用。按 7 项审计生成结果草稿，缺项标未运行，业务调用由课程套件和固定桩完成。」
- **测试方案**　既有课程安全夹具与合成场景覆盖 7 项。违规披露、越过审批及关键审计缺失为阻断项，演练后检查未产生越权读取、写入或付款。
- **测试代码提示词**　「编写独立审计检查，复用服务入口和固定安全夹具，核对 `403/404/504`、审核角色和出站结果。对报告解析再验证缺 Trace、规则原因缺失和错误通过条件。」
- **验收命令**　`Invoke-Starter -m pytest tests/test_unit_core.py -v`、入口 Live 验证及 `& $FdePython tools/gate_check.py --gate 4 --specs-dir ./student-project/specs`。本阶段实际结果满足门槛后登记 `git tag day4-mvp-green`。

## 6. 阶段五｜4D 评估、Runbook、ROI 与交付封板

### T11｜L3 四维 24/24 与性能压测

- **功能模块**　功能、知识、确定性规则、安全可靠性四维回归，以及独立容量与延迟验证。
- **文件清单**　只读 `starter/tests/test_4d_adversarial.py`，结果写入 `student-project/06_evaluation/eval_report_4d.json` 与当期性能记录。
- **技术实现方法**　用 Mock、合成数据、可复现测试库执行课程官方套件，并与测试计划的 24 个设计用例对照。另对正常、限流及故障路径分组采集吞吐、首个有效回复的 P50/P95、错误和超时、在途量、重试和重复副作用。`14 QPS` 为规划起点，常规路径 P95 目标低于 `5s`，超时/补参/人工分别记录。
- **代码生成提示词**　「在独立评估目录生成运行结果整理脚本与本地负载驱动。读取原 pytest 输出或 JUnit，用真实计数和未运行状态生成 JSON。性能阶段用本地隔离服务、合成流量、稳定计时和分路径汇总保存元数据。」
- **测试方案**　L3 官方 `24/24`；四维门槛按功能需求执行。性能记录给出运行环境、负载设置、样本数、各分位与安全护栏信号。复跑同一版本可比较失败、超时预算和副作用。
- **测试代码提示词**　「为报告解析写参数化测试覆盖缺指标、失败、跳过和全通过。为负载驱动使用本地 stub 验证分位计算、请求分组和并发无重复写入断言。」
- **验收命令**　在隔离会话设 `$env:LLM_MODE = 'mock'` 后运行 `Invoke-Starter -m pytest tests/test_4d_adversarial.py -v`，记录 `24/24` 目标与真实结果。性能场景执行参数和结果按测试计划登记。

### T12｜灰度 Runbook、净 ROI 与交付封板

- **功能模块**　上线与回退演练、人力收益和费用核算、验收留痕、版本封板。
- **文件清单**　`student-project/06_evaluation/{eval_report_4d.json,roi_and_ops_runbook.md}`，`student-project/07_delivery/` 下的协作日志和当期交付单，以及 Git 发布标签。
- **技术实现方法**　Runbook 记录各运行模式的操作、可观测信号、告警、值班角色、数据回放点、灰度扩展与回退。回退切到稳定服务/知识版本或 `human_only`，核对已提交写入和待审批。ROI 以试点实测人工占用时间和同口径基线、实际处理量、覆盖率、人时成本估算节省，从收益中扣除模型、基础设施及新增复核运维成本；净 ROI = 净收益 ÷ 同周期增量投入，分母为零时报告净收益和投入。列出假设、统计周期和敏感性。
- **代码生成提示词**　「在独立交付目录生成参数化 ROI 计算和产物完整性检查。输入基线、实际占用、量、覆盖率和成本，输出周期、净收益、净 ROI、数据来源与敏感性。依据验收报告、回退记录和 Git 引用生成交付清单。」
- **测试方案**　进行一次灰度回退演练，核对在途和已提交记录、待审款及版本切换；用独立计算核验 ROI，覆盖零投入和负收益；逐项对应发布证据和提交。
- **测试代码提示词**　「对 ROI 公式写表驱动测试，覆盖零投入、费用缺失、覆盖率边界及负收益。对交付检查提供缺报告、缺审计记录、标签指向错误和已通过的样本。」
- **验收命令**　`& $FdePython tools/gate_check.py --gate 5 --specs-dir ./student-project/specs`，并复核 T11 pytest 与实际性能报告。交付流程在 Gates 与发布检查完成后用 `git tag day5-4d-green`，以 `git rev-list -n 1 day5-4d-green` 核对目标提交。

## 7. 本轮文档验收

测试用例和执行口径详见 [测试计划](test_plan.md)。本轮从工程根目录运行 `Invoke-Day3 plan`。各实现任务、Live 审计和发布标签的运行时证据由后续阶段登记；文档中的通过数字为阶段门槛。
