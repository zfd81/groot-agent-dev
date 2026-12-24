# 工作区配置 `gagents.yaml`

工作区 = 包含 `gagents.yaml` 的目录。脚本从当前目录向上查找，或由环境变量
`GAGENTS_WORKSPACE` 显式指定；工作区根即 Agent 目录、`apis/` 与 `docs/` 所在目录。

## 核心字段

```yaml
# 本机 Groot 工作目录；部署目标是 $GROOT_HOME/agents/<agent>
GROOT_HOME: ~/.groot

# 本机 Groot 访问地址（不带结尾斜杠）
GROOT_URL: http://localhost:8080

# Groot API Key：调 /chat/completions、/models 时需要；为空表示未配置
GROOT_API_KEY: ""
```

- `GROOT_HOME`、`GROOT_URL` 必填且非空；缺少时脚本报错退出。
- **任意自定义键** 都可用于资产里的 `__VAR__` 占位符：例如 MCP 配置写
  `"command": "__MY_MCP_BIN__"`，就在 `gagents.yaml` 加 `MY_MCP_BIN: "/absolute/path/to/mcp"`；
  新增占位符不需要改脚本。这是使用自定义 MCP 的通用机制，不绑定具体 MCP 实现。

## 可选字段：仅在使用 limbs 时

以下字段**不需要**填，除非你使用 [limbs](https://gitee.com/moss81/limbs.git) 提供的 MCP
（`api-proxy` / `cmd-exec` / `file-system` / `web-fetch`）或其 `api-proxy gen-skills`：

```yaml
# limbs 可执行文件绝对路径
LIMBS_BIN: ""

# api-proxy 的 API 定义目录；仓库 apis/ 部署到这里；省略时 `./ga deploy ... apis` 用 $GROOT_HOME/api
API_DIR: ~/.groot/api

# cmd-exec 允许访问的目录（逗号分隔）；设置时每项必须位于工作区内
CMD_ALLOWED_DIRS: ""
```

- 不使用 limbs 的 Agent 只需要上面三个核心字段 + 自己 MCP 的变量；`mcp/` 与 `apis/` 都可以为空。
- `init.sh` 生成的 `gagents.yaml` 总是把这三个可选字段以注释形式列在末尾，用时取消注释即可。
- `LIMBS_BIN`、`API_DIR`、`CMD_ALLOWED_DIRS` 仅在资产里出现对应 `__VAR__` 时才会被使用/预检。

## 解析规则

- 配置为**扁平 YAML**：只支持顶层 `KEY: VALUE`，不支持嵌套、列表、锚点；支持整行注释与
  行内 `#` 注释（值里不要出现 `#`）；值可加单引号或双引号；`~`、`${HOME}`、`$HOME` 会展开。
- 相对路径按**工作区根目录**解析（`GROOT_HOME`、`API_DIR`、`LIMBS_BIN`、`CMD_ALLOWED_DIRS`）。
- `gagents.yaml` 是**唯一**的配置文件，已被 `.gitignore` 忽略，**只填本机**（含本机路径与
  `GROOT_API_KEY`，不要提交）；需要参考字段时看本文件或技能目录的
  `templates/gagents.example.yaml`（仅作模板示例，不会生成到工作区）。

## 首次初始化生成的文件

`init.sh` 在当前目录写出：

| 文件 | 说明 |
|------|------|
| `gagents.yaml` | 唯一本机配置；已存在且无 `--force` 时保留原文件（只补齐其余生成物），覆盖需 `--force` |
| `ga` | 可执行入口命令，转发到技能目录 `scripts/`；内嵌技能目录默认路径 |
| `AGENTS.md`、`CLAUDE.md` | 带 `<!-- groot-agent-dev:start/end -->` 标记的工作区规则；已有文件保留原文并追加，重复运行不重复追加 |
| `.gitignore` | 追加 `gagents.yaml`、`__pycache__/`、`*.py[cod]`、`.pytest_cache/`、`.env`、`.DS_Store`、`.superpowers/`（幂等） |

`init.sh` 不改 `$GROOT_HOME`、不创建 Agent 目录、不创建 `apis/`、不自动提交。

## 三种占位符（不要混淆）

| 写法 | 谁替换、何时 | 用途 |
|------|--------------|------|
| `__LIMBS_BIN__`、`__MY_MCP_BIN__` 等 `__UPPER_SNAKE__` | `deploy.sh` / `gen-skills.sh` 按 `gagents.yaml` 同名变量渲染 | 机器路径与凭证注入（部署时） |
| `${SOME_ENV}` | Groot 运行期展开 | 只用于 MCP 配置 `args`、`env`、`headers` 的值 |
| `$${SOME_ENV}` | limbs 自己（每次调用时） | 只出现在 `apis/*.json` 的 `auth` 与模板里引用凭证（仅 limbs） |

- 仓库资产里**不写机器路径**，一律用 `__VAR__`；变量未定义或为空时部署/生成在预检阶段中止。
- `command` 字段（stdio MCP）对机器相关可执行文件写 `__VAR__` 占位符（例如自定义 MCP 用
  `__MY_MCP_BIN__`，limbs 用 `__LIMBS_BIN__`）；标准系统命令也可直接写绝对路径（如 `/bin/sh`，
  配合 `args` 里的占位符）；不能写 `~` 或相对路径。Groot 不对 `command` 做环境变量展开。
- 渲染只处理 `__UPPER_SNAKE__`，不会改写 `${VAR}` 与 `$${VAR}`。

## 环境变量

- `GAGENTS_WORKSPACE`：显式指定工作区根（跳过向上查找）。
- `GAGENTS_SKILL_DIR`：`_common.sh` 导出的技能目录路径。
- `GROOT_AGENT_DEV_SKILL`：覆盖 `ga` 查找技能目录。定位顺序：该变量 → 各 agent 标准技能目录
  （`~/.agents/skills/groot-agent-dev`、`~/.claude/skills/groot-agent-dev`、
  `~/.codex/skills/groot-agent-dev`、`~/.cursor/skills/groot-agent-dev`、
  `~/.gemini/skills/groot-agent-dev`）→ Claude 插件缓存
  `~/.claude/plugins/cache/*/groot-agent-dev/*/skills/groot-agent-dev`（按版本取最新）→
  `ga` 内嵌路径。
- `GROOT_URL`、`GROOT_API_KEY`、`GROOT_SESSION`：冒烟脚本中环境变量优先于 `gagents.yaml`。
- `eval "$(./ga env)"` 导出 `GROOT_HOME`、`GROOT_URL`，以及非空时的 `API_DIR`、`LIMBS_BIN` 与
  `GROOT_API_KEY`（stdout 是终端时不打印 Key 值）。
