<!-- groot-agent-dev:start -->
# Groot Agent 工作区（groot-agent-dev）

本目录是 Groot Agent 工作区，由 `groot-agent-dev` 技能初始化。入口命令是工作区根目录的 `./ga`
（`new` / `deploy` / `gen-skills` / `check` / `smoke` / `remove` / `env`）。

- 创建、修改、调试、测试、发布、删除 Groot Agent 时，先调用 `groot-agent-dev` 技能，并配合
  Superpowers 流程（brainstorming → writing-plans → TDD → 调试 → 验证 → 手册 → 评审）。
- 一级目录中含 `agent.md` 的是 Agent 目录，目录名即 Agent 名：匹配
  `^[A-Za-z][A-Za-z0-9_-]{0,30}$`，不能叫 `groot`。
- 全局 api-proxy 的 API 定义放 `apis/<name>.json`；生成 `skills/` 时用
  `./ga gen-skills <agent> [api...]`，生成物不得手改。
- 机器路径只写 `__UPPER_SNAKE__` 占位符，变量放本机 `gagents.yaml`（git 忽略）；
  任何密钥、令牌不得写进仓库文件、手册或日志。
- 每个 Agent 目录必须有 `README.md` 使用手册（仓库侧文档，不随部署发布）。
- 部署后 `agent.md`、`mcp/`、`apis/` 需重启 Groot 生效；`skills/` 下一次请求即生效。
  脚本不自动重启 Groot，只提醒。
<!-- groot-agent-dev:end -->
