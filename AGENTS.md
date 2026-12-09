# AGENTS.md — 云帆优选受控 AI 客服项目协作规范

本工程用于 FDE 实战营 2.0。课程资料与基础代码按天装入，学员作业和工程实现按目录维护。

## 目录与职责

| 路径 | 用途 |
| --- | --- |
| `docs/` | 课程文档、架构说明与 `docs/docs_spec/` 规范。 |
| `data/` | 只读原始业务数据、知识库、数据库样本和评估数据。 |
| `schemas/` | 只读 YAML 交付物校验契约。 |
| `starter/` | 工程实现、课程基础设施与自动化测试。 |
| `student-project/` | 学员作业与交付物的唯一归档位置，包含 `01_business_discovery` 至 `07_delivery` 及 `specs/`。 |
| `tools/` | 工程体检、数据校验与验收脚本。 |
| `.agents/skills/` | 项目协作 Skill。 |

## 工程红线

1. 保持 `data/`、`schemas/`、`starter/tests/` 和后续发放的 `starter/src/core/` 只读。禁止通过删改样本、修改验收脚本或放宽测试断言通过校验。
2. 按课程阶段实施。Day 0 仅搭建目录和配置，禁止提前编造业务模块、测试源码或尚未发放的数据。
3. `.env` 保持 `LLM_MODE=mock` 和 `OPENAI_API_KEY=`。真实密钥不得写入 Day 0 工程或提交到 Git。`.env` 与 `.venv/` 保持被忽略，项目首次初始化 Git 前先用 `git status` 验证。
4. 多文件变更前先列 Plan，写清文件、改动和红线，按用户授权落盘。
5. 运行当前阶段的验收脚本或指定的 `pytest` 命令，原样报告实际结果，并在 `student-project/07_delivery/ai_agent_task_log.md` 记录协作边界和核验情况。

## 开发环境

使用 Python 3.12 或更新版本，优先使用项目的 `.venv`。Day 0 体检命令为 `python tools/check_day0_setup.py --project-dir .`，在工程根目录运行。
