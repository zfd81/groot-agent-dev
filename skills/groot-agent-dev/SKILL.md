---
name: groot-agent-dev
description: 创建、修改、调试、测试、发布、删除 Groot Agent（智能体），写或更新 Agent 使用手册，配置 MCP，或把 Agent 部署到本地 Groot 时使用。用户说“创建一个 xxx 智能体 / 做个 Groot Agent / 改 agent / 发布 agent / 删 agent / 测 agent”时必须使用本技能，并配合 Superpowers 流程完成设计与实现。
---

# Groot Agent 开发（groot-agent-dev）

本技能是标准 Agent Skill（`SKILL.md` + `scripts/` + `references/` + `templates/`），可在任何支持
Agent Skills 的智能体（Claude Code、Codex、Cursor 等）中加载。它让 Agent 在**任意工程目录**
配合 Superpowers 完成 Groot Agent 的创建、修改、调试、测试、发布、删除与使用手册维护。
工作区（包含 `.groot-agent.yaml` 的目录）由本技能初始化；技能与脚本路径相互独立。

**命令只是执行层**：用户用自然语言提出需求即可，由你读本技能后通过 shell 调用 `./ga` 与
`scripts/` 下的脚本；`./ga ...` 也是用户可手工复现的命令，会写进 Agent 使用手册。

## 第一步：定位或初始化工作区

1. 从当前目录向上查找 `.groot-agent.yaml`（也可设 `GAGENTS_WORKSPACE` 指定工作区）。
2. 找不到时，向用户确认本地 Groot 配置并用 `init.sh` 初始化（`cwd` 作为工作区根）：
   - `GROOT_HOME`：本机 Groot 工作目录，默认 `~/.groot`（部署目标是 `$GROOT_HOME/agents/<agent>`）
   - `GROOT_URL`：本机 Groot 访问地址，默认 `http://localhost:8080`
   - `GROOT_API_KEY`：Groot API Key（Web 界面「设置 → API Keys」创建），可先留空
   - 其他变量不预置、没有固定清单：**任何资产**（`mcp/*.json`、`agent.md`、
     `skills/*/SKILL.md`、`apis/*.json`）里出现一个 `__VAR__` 占位符，就在 `.groot-agent.yaml`
     追加同名 `KEY: VALUE`（变量名与取值由该 MCP/资产决定）；用到具体 MCP 实现（如可选的
     limbs 模板）时按其占位符追加即可。**不使用外部 MCP 时不需要安装任何 MCP 工具。**

   运行（只传本地 Groot 三项；MCP/资产变量用时再编辑生成的 `.groot-agent.yaml` 追加）：

   ```bash
   bash <本技能目录>/scripts/init.sh \
     --groot-home ~/.groot --url http://localhost:8080 --api-key ""
   ```

   `init.sh` 生成 `.groot-agent.yaml`（唯一本机配置，git 忽略）、`./ga`、`AGENTS.md`、
   `CLAUDE.md`（带标记规则片段，已有文件保留原文并追加）与 `.gitignore` 条目。已存在
   `.groot-agent.yaml` 时保留原配置，只补齐 `ga`、规则片段与 `.gitignore`（覆盖配置需 `--force`）。
3. 已有 `.groot-agent.yaml` 时直接读取；若工作区还没有 `./ga`，运行上面的 `init.sh` 接入（不会覆盖
   已有配置）。工作区根下的 `docs/superpowers/specs/` 放设计文档、`docs/superpowers/plans/`
   放实施计划。

## 动手前先读参考文档

按需读取本技能目录 `references/`：

- `config.md`：`.groot-agent.yaml` 字段、三种占位符、`init.sh` 生成的文件、环境变量与工作区发现
- `agent-contract.md`：`agent.md` / `SKILL.md` / `mcp/*.json` / `apis/*.json` 格式与运行期行为（**写或改任何资产前必读**）
- `workflow.md`：命令、部署、gen-skills、校验、冒烟、删除、排错速查与发布前清单
- `readme-spec.md`：Agent 使用手册（`README.md`）推荐 7 节骨架（可额外加节）、每节必答与自检
- `mcp-cookbook.md`：通用 MCP 配置步骤与模板（limbs 的四种 MCP 作为可选附录）

## 强制 Superpowers 流程

所有 Agent 开发和修改中，**凡能用 Superpowers 的必须使用对应技能**，不得跳过、不得用自行发挥
代替；同时**不得随意添加或修改**：改什么、怎么改以用户需求和已确认的设计/计划为准，不擅自新增或
删改规则、提示词、资产、文件或无关内容。

| 场景 | 技能 |
|---|---|
| 需求澄清、边界与方案设计 | `superpowers:brainstorming` |
| 写实施计划 | `superpowers:writing-plans` |
| 执行计划 | `superpowers:executing-plans` 或 `superpowers:subagent-driven-development` |
| 写实现前先写失败测试（脚本/校验等可自动化产物） | `superpowers:test-driven-development` |
| 排查 bug、MCP 起不来、模型不按预期选 Skill | `superpowers:systematic-debugging` |
| 委派独立任务 | `superpowers:dispatching-parallel-agents`（提示中写明子代理应加载的技能） |
| 提交前评审 / 收到评审意见 | `superpowers:requesting-code-review`、`superpowers:receiving-code-review` |
| 声称完成前 | `superpowers:verification-before-completion` |

默认顺序：brainstorming → writing-plans →（按需 executing / subagent-driven）→
test-driven-development → systematic-debugging → verification-before-completion → 更新 README →
requesting-code-review。各 agent 加载技能的方式不同（Claude Code 用 `Skill` 工具按名称加载；
其他 agent 用其自身 skills 机制），以 `superpowers:brainstorming` 等名称为准。未安装 Superpowers
时提示用户在所用 agent 中安装（Claude Code 可装 `superpowers@claude-plugins-official`；其他
agent 按其 skills/plugins 机制），不要绕过流程。

## 主要场景

1. **创建 Agent**：先 `brainstorming` 定边界（解决什么问题、不解决什么、输入输出；只是某条
   流程优先做成 Skill；需要外部工具时用自定义 MCP（通用 `mcp/*.json`）；可选地使用 limbs 的
   api-proxy 代理固定 HTTP 接口；能用现有工具组合解决的不新增 MCP；不用外部 MCP 就不需要装
   limbs），写设计文档与 `writing-plans` 计划；`./ga new <agent>` 建骨架（`agent.md`、
   `README.md`、`mcp/`、`skills/`）；写 `agent.md`、`skills/<name>/SKILL.md`（委派只在 `agent.md`
   frontmatter 的 `agents` 声明，不需要委派显式写 `agents: []`；正文禁止写委派内容）；需要 MCP 时按
   `mcp-cookbook.md` 写 `<agent>/mcp/<name>.json`（`command` 用 `__VAR__` 占位符，如自定义
   `__MY_MCP_BIN__`；标准系统命令可直接写绝对路径如 `/bin/sh`；远程 MCP 用 `baseUrl`）；仅使用 limbs api-proxy 时再写
   `apis/<name>.json` 并 `./ga gen-skills <agent> <api_name...>`；`./ga check <agent>`；按
   `readme-spec.md` 写完 `README.md` 再 `./ga check`；`./ga deploy <agent> [apis]`；提醒用户
   重启 Groot；`./ga smoke <agent>` 并做一次真实对话。
2. **修改 Agent**：先读该 Agent 的 `README.md` 与资产 → 更新设计文档 → 改
   `agent.md`/`skills`/`mcp`（以及使用 limbs 时的 `apis`）→ 改过 `apis` 要重新
   `./ga gen-skills` → `./ga check` → `./ga deploy` → 提醒重启 Groot → `./ga smoke` →
   同步 README 对应章节。
3. **新增 MCP**：读 `mcp-cookbook.md`，写 `<agent>/mcp/<name>.json`（`isActive` 显式 `true`、
   `command` 为 `__VAR__` 占位符（或标准系统命令如 `/bin/sh`）、`name` 同 Agent 唯一；
   占位符对应的变量按同名键加到 `.groot-agent.yaml`；
   通用模板 `templates/mcp-generic.json`、远程模板 `templates/mcp-remote.json`），
   新占位符对应的变量只加到 `.groot-agent.yaml`，不改脚本；`./ga deploy <agent>` 后重启
   Groot，核对 `/web/health`、`/web/tools`。
4. **新增 API 与生成 Skill（可选，仅使用 limbs api-proxy）**：若用户已装 limbs 并选择
   api-proxy：在 `apis/<name>.json` 写定义（`description` 说明调用时机与错误语义；`${param}`
   必须在 `parameters` 声明；`required` 与 `default` 不并存；认证用 `$${ENV_VAR}`）；
   `./ga gen-skills <agent> <api_name...>` 生成 Skill（生成物禁止手改）；`./ga deploy <agent> apis`；
   重启 Groot。未安装 limbs 时不要走这条：改用手写 Skill 或自定义 MCP，不要要求用户安装 limbs。
5. **校验与冒烟**：`./ga check [agent...]` 无凭证静态校验；`./ga smoke [agent]` 三层冒烟
   （健康检查 / API 层的 `GROOT_API_KEY` / Web 层的 `GROOT_SESSION` Cookie）；缺凭证的层标
   「跳过」不算通过；`eval "$(./ga env)"` 后可手动 curl `$GROOT_URL/chat/completions`
   （路径不带 `/v1`）做真实对话。
6. **删除 Agent**：`./ga remove <agent>` 先打印将删路径，向用户确认后 `./ga remove <agent> --yes`；
   提醒全局 `apis/*.json` 不自动删除、重启 Groot。
7. **排错**：按 `workflow.md` 的排错速查逐项核对 `/web/health`、`/web/tools`、`/web/skills`、
   MCP 的 `command` 渲染路径与配置变量（使用 limbs api-proxy 时再查 `LIMBS_BIN`、`API_DIR` 凭证）
   以及 Groot 重启状态；用 `systematic-debugging`，不凭猜测修。

## 脚本与命令

在目标工程（工作区）根目录可运行 `./ga ...`（`ga` 转发到技能目录 `scripts/`）：

| 命令 | 作用 |
|---|---|
| `./ga new <agent>` | 创建 Agent 骨架（`agent.md`、`README.md`、`mcp/`、`skills/`） |
| `./ga deploy [--dry-run] [agent...] [apis]` | 预检占位符后同步到 `$GROOT_HOME/agents/`（`apis` 时同步到 `API_DIR`）并渲染 |
| `./ga gen-skills <agent> [api...]` | 可选（需 limbs api-proxy）：由 `apis/*.json` 生成 Skill 到 `<agent>/skills/` |
| `./ga check [agent...]` | 静态校验资产、手册与 API 定义 |
| `./ga smoke [agent]` | 三层冒烟 |
| `./ga remove <agent> [--yes]` | 删除 Agent（默认只打印） |
| `./ga env` | 导出配置环境变量：`eval "$(./ga env)"` |

## 硬性约束摘要

- **命名**：Agent 名 = 目录名，`^[A-Za-z][A-Za-z0-9_-]{0,30}$`，不能叫 `groot` 或 `apis`；
  Skill 目录名与 `SKILL.md` frontmatter `name` 一致且匹配 `^[A-Za-z][A-Za-z0-9_-]{0,63}$`。
- **资产格式**：非 `groot` 的 `agent.md` 必须有非空 `description`；`agents` 不列自身/`groot`；省略
  `agents` 键 = 可委派给所有其他 Agent，不需要委派时必须显式写 `agents: []`；**委派只在 `agents`
  声明，正文禁止写委派内容**（`call_agent`、`agent_name`/`task`、可委派名单、路由说明、「委派要求」
  等；Groot 会自动挂载工具并追加委派说明，重复写会导致返回内容错误）；
  `mcp/*.json` 的 `isActive` 必须显式 `true`、`type` 只支持 `stdio`/`sse`/`streamable_http`、
  stdio 的 `command` 用 `__VAR__` 占位符（如 `__MY_MCP_BIN__`）或标准系统命令（如 `/bin/sh`），
  远程类型写 `baseUrl`；使用 limbs api-proxy 时
  `apis/*.json` 的 `description` 必填且 ≤1024 字符。
- **占位符（通用规则）**：仓库资产只写 `__UPPER_SNAKE__` 占位符，每个占位符在本机 `.groot-agent.yaml`
  有同名 `KEY: VALUE`（变量名/数量由所用 MCP 与资产决定，没有预设清单）；`${VAR}` 与 `$${VAR}`
  不被渲染；变量缺失或为空时部署/生成在预检阶段中止。**哪些值要写成占位符由 AI 读 MCP 文档/源码
  判定**（机器路径/随本机变化/凭证→占位符，固定常量→直接写），用户只提供 MCP 位置与文档。
- **安全**：任何密钥、令牌不写进仓库资产、使用手册、日志或示例；手册里只写变量名与
  `<your-xxx>` 占位；使用 limbs 时 `CMD_ALLOWED_DIRS` 必须位于工作区内、不把 `/` 放进
  `file-system` 白名单。
- **每 Agent 必须有 `README.md`**：按 `readme-spec.md` 的 7 个核心章节写（可额外加节），给人和 AI 照着部署与验证；
  它是仓库侧文档，不随部署发布（`deploy.sh` 排除根级 `README.md`）。
- **生效方式**：`agent.md`、`mcp/`、`apis/` 改动需重启 Groot；`skills/` 下一次请求即生效；
  技能脚本不自动重启 Groot、不自动 git commit，只提醒用户。
- **完成定义**：`./ga check` 通过；`./ga deploy` 成功并已提醒重启；`./ga smoke` 通过（跳过的
  层如实说明，不能当通过）；手册与资产一致；开发过程按 Superpowers 流程执行。
