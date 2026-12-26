<!-- groot-agent-dev:start -->
# Groot Agent 工作区（groot-agent-dev）

本目录是 Groot Agent 工作区，由 `groot-agent-dev` 技能初始化。入口命令是工作区根目录的 `./ga`
（`new` / `deploy` / `gen-skills` / `check` / `smoke` / `remove` / `env`）。

- 创建、修改、调试、测试、发布、删除 Groot Agent 时，先调用 `groot-agent-dev` 技能，并配合
  Superpowers 流程（brainstorming → writing-plans → TDD → 调试 → 验证 → 手册 → 评审）。
  **凡能用 Superpowers 的必须使用对应技能**，不得跳过或自行替代；**不得随意添加或修改**：
  改动以用户需求和已确认的设计/计划为准，不擅自新增或删改规则、提示词、资产、文件或无关内容。
- 一级目录中含 `agent.md` 的是 Agent 目录，目录名即 Agent 名：匹配
  `^[A-Za-z][A-Za-z0-9_-]{0,30}$`，不能叫 `groot` 或 `apis`。
- `agent.md` 的委派只通过 frontmatter 的 `agents` 声明；正文不要写 `call_agent`、`agent_name`/`task`
  参数、可委派名单或「委派要求」等调用机制，Groot 会自动挂载工具并追加委派说明；正文只写业务
  路由与结果整合规则。`agents: []` 时正文不提委派。
- MCP 配置写 `<agent>/mcp/<name>.json`：`isActive` 显式为 `true`，`command` 用 `__VAR__`
  占位符或标准系统命令（如 `/bin/sh`）；远程 MCP 写 `baseUrl`；占位符对应的变量（如自定义的
  `MY_MCP_BIN`）加到本机 `.groot-agent.yaml`。
- 仅当使用 limbs 的 api-proxy 时：API 定义放 `apis/<name>.json`，用
  `./ga gen-skills <agent> [api...]` 生成 Skill，生成物不得手改。
- 机器路径只写 `__UPPER_SNAKE__` 占位符，变量放本机 `.groot-agent.yaml`（git 忽略）；
  任何密钥、令牌不得写进仓库文件、手册或日志。
- 每个 Agent 目录必须有 `README.md` 使用手册（仓库侧文档，不随部署发布）。
- 部署后 `agent.md`、`mcp/`、`apis/` 需重启 Groot 生效；`skills/` 下一次请求即生效。
  脚本不自动重启 Groot，只提醒。
<!-- groot-agent-dev:end -->
