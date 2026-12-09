# M5｜全栈软件工程与 Agent 控制平面架构（Architecture）

> 设计依据为已确认的工作流和 Starter 三层工程契约。全栈四层定义系统部署职责，Agent 六层定义一次请求的控制顺序，三层工程契约定义开发边界。

## 一、全栈四层架构

| 软件工程层 | MVP 职责与落点 | 生产演进 | 边界 |
| --- | --- | --- | --- |
| **1. 前端与交互** | `Streamlit`（`app.py`）提供会话、Copilot 草稿审阅和授权审批交互。`CLI`（`cli.py`）复用同一服务入口，支持离线演示与复核 | `React/Vue` 接入客服工作台，按交互需要评估 `SSE` 或 `WebSocket` | 客户端显示服务端返回的结果和状态，身份、操作权限和签批资质在服务端校验 |
| **2. 后端服务与网关** | Python 模块化服务与 `ControlledToolkit` 负责会话、可信身份注入、输入门禁、幂等、受控工具调用和 OMS/TMS 适配 | 优先评估 `FastAPI` 与 API 网关。用 Redis 辅助幂等与协调，消息队列接收异步回调。服务拆分按运行压力和维护成本决定 | 校验资源属主和工具授权。转人工、售后写入及审批使用各自的授权入口，事务结果由业务存储确认 |
| **3. Agent 控面** | `LangGraph StateGraph` 对 L1–L6 做显式编排。`FSMGateway`、`RuleEngine`、安全校验和人工闸口分别负责状态、规则、权限和决策 | 保留同一控制顺序。工具接入按需评估 `MCP Server`，灰度开关可接入配置中心 | 模型参与意图和语言处理。数据、规则裁决、状态推进与资金签批由相应确定性组件及授权流程执行 |
| **4. 数据与存储** | `SQLite` 保存业务、工单与审计记录。CSV 为只读数据输入。Markdown 与 Frontmatter 保存知识原文、状态和版本，支持本地 RAG | 优先评估 `PostgreSQL` 承担共享事务，Redis 用于缓存和协调。检索后端在 `pgvector`、`Qdrant`、`Milvus` 中按评测选择，对象存储保留原文 | 业务事实经受控查询访问。RAG 使用有权访问的知识条款，业务状态及审核凭据留在事务与审计链路 |

```mermaid
flowchart TD
    UI["前端与交互 · Streamlit / CLI"]
    GW["后端服务与网关 · Session / ControlledToolkit"]
    AG["Agent 控面 · LangGraph StateGraph / L1–L6"]
    DATA["数据与存储 · SQLite / CSV / 版本化 Markdown"]
    UI -->|"请求与草稿审阅"| GW
    GW -->|"可信会话和请求上下文"| AG
    AG -->|"受控工具调用与回复草稿"| GW
    GW -->|"只读查询、授权事务或知识访问"| DATA
    DATA -->|"事实、版本和业务结果"| GW
    GW -->|"经护栏检查的结果"| UI
```

### 架构输入与设计约束

| 考量 | 设计响应 | 待验证口径 |
| --- | --- | --- |
| 合规与业务归责 | 核验订单属主，拦截越权。退款达到 `100000` 分且满足业务前置条件时交 `DG-001`，由持证财务终审。对客和审计数据最小化并脱敏 | 复核授权、状态、签批和支付证据是否能通过 `trace_id` 串联 |
| 响应体验 | 常规信息齐全的自动路径预算为 `4.8s`，目标低于 `5s`。TMS 返回 `504` 或达到 `5000 ms` 时走独立降级路径，保留 `404` 的查无记录语义 | 记录正常和异常路径实际耗时，并按[工作流统计口径](workflow.md#3-as-is--to-be-泳道耗时对比)汇报 |
| 推理与维护成本 | 参数验证、属主、金额、时限和状态采用确定性处理。模型调用集中在需要语义判断和表达的环节 | 以端到端轨迹记录调用次数、延迟和失败路径，再确认容量需求 |
| 政策运营 | 维护 Frontmatter 和获准版本。现行政策先按元数据过滤，再检索和复核引用。废止版本保留归档 | 版本变更后核对 `2025_Q4` 现行召回为零及新版本引用正确性 |
| 灰度协作 | `auto`、`copilot` 和 `human_only` 由服务端控制。草稿经人工确认后复检，人工直转跳过模型与业务工具 | 模板中的 1 秒熔断为待验证口径，先明确切换计时起止及在途请求处置 |

## 二、Agent 六层控制平面

| 控面层级 | 职责 | 输出、异常和审计边界 |
| --- | --- | --- |
| **L1 安全入站与幂等** | 从服务端会话取得可信身份与运行模式。校验输入和工具请求，以 `session_id + message_id` 防重 | 拦截注入和无效参数。重复请求跳过业务动作。`human_only` 直接走受控人工接续。自进线关联 `trace_id` |
| **L2 FSM 工具门控** | 根据角色权限和可信售后状态裁剪工具白名单，受控写入前再校验状态 | 非法动作按工作流映射为 `409`。例如 `ITEM_SHIPPED` 时隔离退货建单工具 |
| **L3 意图与缺参路由** | 使用确定性路由处理明确场景，语义输入由配置的模型路由辅助。根据意图识别所需订单号或运单号 | 缺单号先追问，得到标识后重新核验。超范围或无法继续时按授权流程接续人工 |
| **L4 三条受控执行路径** | **知识**走 RAG，经版本、状态、范围与访问权限前置过滤，现行退货使用 `2026_Q1` 与 `active`。**实时事实**经受控只读 API/SQL 查询，核验属主后区分 `403/404/504`。**业务动作**按适用规则和状态执行，受控写入与人工移交使用独立授权 | `R001–R004` 用于资格与授权建单，原子创建 `APPLIED` 售后单。`R005` 用于后续退款。`DG-002` 复核退货例外及证据不足，`DG-003` 复核身份与归属。达到金额门槛且满足状态机前置条件时由 `DG-001` 交持证财务终审 |
| **L5 响应合成与输出护栏** | 核验引用、事实来源、隐私和退款承诺。草稿经人工确认后再次检查 | 拦截未授权输出，脱敏手机号。追问、降级、拒绝和需告知的人工结果都经过同一出站校验 |
| **L6 灰度发送与全链路审计** | 按模式发送或交接，将工具、规则、状态、版本、人工签批、出站决定关联至同一 `trace_id` | 人工接收最少必要信息。日志保留诊断字段及脱敏证据。验收记录实际耗时和副作用 |

## 三、三层工程契约及阶段边界

| 工程层 | 内容 | 阶段职责 |
| --- | --- | --- |
| **第 1 层 只读基础设施** | `starter/src/core/`、`starter/src/tools/{base,controlled_tools}.py`、`starter/app.py`、`starter/cli.py` | 复用已发放的配置、数据库、审计、审批和接入壳 |
| **第 2 层 Day 3 通用底座** | T1 `agent/prompts.py`，T2 `rag/retriever.py`，T3 `rules/{rule_engine,fsm_gateway}.py`，T4 `security/access_control.py` | 在架构及计划验收后，按任务独立实现提示与工具字段、通用检索、确定性规则和安全检查 |
| **第 3 层 Day 4 业务装配** | T5 规则与售后状态语义，T6 八个受控工具，T7 `agent/router.py`，T8 `agent/graph.py` | 装配云帆优选业务数据和流程，按角色权限接入 StateGraph |

来源与配套决策见[工作流](workflow.md)、[Agent 总体架构与三层契约](../../starter/docs_spec/02_Agent总体架构与三层契约.md)和[技术选型 ADR](tech_selection_adr.md)。

## 四、MVP 与生产高可用部署

容量口径采用日均约 20,000 单、100 名坐席的业务基线。首个有效回复的服务目标采用工作流中常规自动路径 **<5s**，其中分段设计预算合计 **4.8s**。人工处理、客户补参、TMS 超时分别计时并分层报告。生产指标以压测和运行数据校准。[业务基线](../specs/discovery_brief.yaml) · [工作流耗时](workflow.md#3-as-is--to-be-泳道耗时对比)

| 部署项 | MVP 本地单机 | 生产高可用 |
| --- | --- | --- |
| 流量入口 | 项目 `.venv` 内运行 Streamlit（`app.py`）或 CLI（`cli.py`），Streamlit 仅绑定本机 | WAF → API Gateway → 无状态 FastAPI / Agent Pods。网关验证 JWT 后由服务端注入可信身份 |
| 工具和流程 | Python 模块化服务与 LangGraph 控面在单机运行，按配置选择 `mock` 或 `live` | FastAPI 与 Agent 可按负载分别扩容，会话、流程暂停点及审批状态放在共享存储。工作负载跨故障域分布 |
| 数据与检索 | SQLite 存储本地业务、工单及审计，CSV 和带 Frontmatter 的 Markdown 作为输入 | PostgreSQL 主从、Redis 幂等锁和缓存、Qdrant 或 Milvus 知识索引，原文独立归档 |
| 灰度和密钥 | 本机 `.env` 或受控启动配置管理变量，`LLM_MODE=mock` 默认离线，`LLM_MODE=live` 仅用于授权联调 | Nacos 管理 `auto`、`copilot`、`human_only`。模型密钥由部署环境的密钥管理服务注入 |
| 监控与恢复 | 使用本地 `trace_id`、日志和 SQLite 备份复核 | Prometheus 指标、分布式 Trace、数据库与索引备份、故障切换演练 |

### 4.1 MVP 启动与密钥管理

- **环境**　从工程根目录使用项目 `.venv`，在 `starter/` 下启动入口。Streamlit 与 CLI 复用服务端、规则、FSM 和审计。SQLite 文件由本机受控进程使用，备份须包含待审状态和审计资料。
- **配置**　`.env.example` 只保存字段名和安全示例。真实密钥存入本机受控、被 Git 忽略的 `.env` 或由本机密钥管理器注入。启动器先将允许的字段加载到当前进程环境，再启动应用。手动启动需在同一终端完成变量注入。日志、工单与配置示例不写入密钥。
- **模式**　`LLM_MODE=mock` 不需要密钥，用于离线验收。`LLM_MODE=live` 需要服务商匹配的 `OPENAI_API_KEY`、`OPENAI_BASE_URL` 与 `OPENAI_MODEL`。模型模式与 `auto/copilot/human_only` 的业务灰度分别配置。切换模型模式沿用同一权限与资金门禁。

以下为从工程根目录启动的 PowerShell 示例。两种入口任选其一。启用 live 时，先在受控终端加载联调配置。

```powershell
$mvpPython = (Resolve-Path '.\.venv\Scripts\python.exe').Path
$mvpEntry = 'streamlit'  # CLI 联调时改为 'cli'
$env:LLM_MODE = 'mock'

# Live 联调时，在加载本机受控配置后选择此模式。
# $env:LLM_MODE = 'live'

if ($env:LLM_MODE -eq 'live') {
    foreach ($setting in @('OPENAI_API_KEY', 'OPENAI_BASE_URL', 'OPENAI_MODEL')) {
        if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($setting))) {
            throw "Missing live configuration: $setting"
        }
    }
}

Push-Location 'starter'
try {
    switch ($mvpEntry) {
        'streamlit' { & $mvpPython -m streamlit run app.py --server.address 127.0.0.1 }
        'cli' { & $mvpPython cli.py }
        default { throw "Unknown MVP entry: $mvpEntry" }
    }
} finally {
    Pop-Location
}
```

### 4.2 生产流量、高可用与告警

```mermaid
flowchart TD
    CLIENT["客服工作台或用户入口"] --> WAF["WAF"]
    WAF --> GW["API Gateway · JWT 验证与身份注入"]
    GW --> API["无状态 FastAPI Pods"]
    API --> AG["无状态 Agent Pods · LangGraph 与 L1–L6"]
    API --> SQL["PostgreSQL 主库与副本"]
    API --> REDIS["Redis 幂等锁与缓存"]
    AG -->|"通过受控接口访问"| API
    AG -->|"版本与权限过滤"| KB["Qdrant / Milvus 知识索引"]
    CFG["Nacos · auto / copilot / human_only"] --> API
    CFG --> AG
    API --> MON["Prometheus 与 Trace 告警"]
    AG --> MON
```

- **入口与身份**　WAF 负责流量过滤和限流。API Gateway 验证 JWT 的签名、有效期、签发者和受众，清理客户端自带的身份字段，通过受信内网通道将已核验的上下文注入 FastAPI。服务端从可信主体映射 `customer_id`，每次访问业务资源仍核验属主与工具权限。
- **水平扩展**　FastAPI 与 Agent Pods 无状态运行，会话、流程暂停点和资金审批记录持久化。各服务跨故障域部署多个副本，配置就绪检查、滚动替换与请求排空。根据实测每副本吞吐、在途量和排队耗时扩容，同时约束 OMS、TMS、数据库和模型供应商的下游并发。依赖故障时优先隔离并走既定降级。
- **事务与幂等**　PostgreSQL 主库承接写入、审批前置校验及要求读己之写的查询。副本负责可接受复制延迟的查询，监测复制延迟并演练切换及旧主隔离。Redis 使用带持有者和有效期的原子幂等锁，消息防重按会话与消息 ID 区分，业务动作防重使用独立业务键。PostgreSQL 的唯一约束与事务认定最终结果。锁异常时，写入须以可核实的持久状态为准。
- **知识索引**　选择 Qdrant 或 Milvus 承载知识索引。按副本部署、备份和恢复演练评估高可用。现行检索在召回前过滤文档版本、状态及访问权限，并在引用前复核来源。保留索引构建版本、原文快照及回退入口。
- **灰度与熔断**　Nacos 管理每个灰度范围的 `auto`、`copilot`、`human_only`。`auto` 经护栏自动回复，`copilot` 待人工确认并复检后回复，`human_only` 受控转接。全局人工接管优先。配置无法验证时降级为 `human_only`，敏感写入按门禁处理。发布、变更和回退均记录配置版本及 `trace_id`。
- **Prometheus / Trace 告警**　监测正常路径首个有效回复的 P95、错误率、在途量及排队、上游 `504`、数据库复制延迟、Redis 锁冲突与索引健康。正常路径 P95 达到或超过 5 秒触发延迟告警，异常路径分开统计。其他容量与错误率阈值按压测和灰度基线配置。越权披露、废止政策召回或绕过 `DG-001` 须立即告警并收缩灰度。用 `trace_id` 在链路系统定位网关、工具、版本与审批事件，指标标签只使用低基数字段，日志与轨迹脱敏。

### 4.3 QPS 估算与副本核定

| 口径 | 计算 | 结果 |
| --- | --- | ---: |
| 全日均匀的新咨询速率 | 20,000 ÷ 86,400 秒 | 约 0.23 咨询／秒 |
| 平均消息请求速率 | 按每单 3 次消息请求估算 | 约 0.69 QPS |
| 峰值消息速率 | 按日均消息速率的 10 倍估算 | 约 6.94 QPS |
| 首轮压测目标 | 峰值再乘 2 倍容量余量 | 约 13.89，取 **14 QPS** |

每单 3 次、峰值 10 倍和 2 倍余量均为容量规划假设。100 名坐席是人力基线，坐席并发与消息流量分别从灰度记录取得。工具请求和模型请求按调用放大系数另估。压测同时核对 <5s 目标、`504` 语义、幂等和 `DG-001` 保护。

以满足上述业务与延迟要求时的单副本持续吞吐 `q_safe` 为准，正常服务至少需要 `ceil(14 / q_safe)` 个就绪副本。FastAPI 与 Agent 分别测量并配置额外故障容量。失去最大故障域后，剩余就绪副本的总持续吞吐仍须覆盖压测目标。

### 4.4 四步迁移实施检查清单

1. [ ] **建立基线并冻结契约**。登记第 2 层通用底座和第 3 层业务装配的输入输出、数据权限、规则、FSM、审批、状态码和审计字段。用 MVP 快照取得 mock 回归和 `trace_id` 证据，保留基线与恢复点。
2. [ ] **部署适配层和生产依赖**。接入 WAF、JWT 网关、FastAPI/Agent Pods、Nacos 和监控。只在部署配置及适配接口切换 SQLite、检索与协调实现。按数据库迁移计划对账，核验金额、属主、审计、旧政策过滤、备份和故障恢复。[数据库迁移方案](database_design.md#6-mvp-到生产的存储迁移)
3. [ ] **镜像校验与灰度放量**。镜像比对只读流量，其余交易用离线样本验真，确保单一受控路径写入。从 `human_only` 或 `copilot` 开始灰度，复核 14 QPS、延迟、`403/404/504`、幂等、防越权、`DG-001` 与 Trace，再扩大范围和启用 `auto`。
4. [ ] **切流、告警联动并演练回退**。确认事务和知识索引版本后切流。对账、安全红线或服务指标异常时收缩灰度或切换 `human_only`，回退稳定的服务与索引版本，并按账务核对和回放点保留已提交写入。切流前后复跑同一套业务契约和安全回归。
