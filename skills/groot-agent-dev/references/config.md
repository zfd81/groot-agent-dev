# 工作区配置 `.groot-agent.yaml`

工作区 = 包含 `.groot-agent.yaml` 的目录。脚本从当前目录向上查找，或由环境变量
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
- `GROOT_API_KEY` 可空，由 Web 界面「设置 → API Keys」创建，只写在本机 `.groot-agent.yaml`。

## 资产变量（通用规则）

资产里机器相关或随本机变化的值一律写成 `__UPPER_SNAKE__` 占位符，并在 `.groot-agent.yaml` 用
**同名顶层 KEY** 定义，部署/生成时替换成它的值：

- 适用于 `mcp/*.json` 的任意字符串字段（`command`、`args`、`env`、`baseUrl` 等），也适用于
  `agent.md`、`skills/*/SKILL.md`、`apis/*.json` 中的占位符。
- **变量名由使用它的 MCP/资产决定，没有固定清单、没有预设参数表**：MCP 需要哪些参数，就在它的
  配置里写对应占位符，再在 `.groot-agent.yaml` 加同名变量。例如某 MCP 配置写
  `"command": "__SOME_MCP_BIN__"`，就加 `SOME_MCP_BIN: "/absolute/path/to/some-mcp"`；
  这里的变量名只是示例，可换成任何 `[A-Z][A-Z0-9_]*` 名字。
- **谁判定**：AI/开发者读 MCP 文档、`--help`或源码后判定——随本机变化/敏感的路径与凭证用占位符，
  固定常量直接写在资产里；用户只需给 MCP 位置与文档，不需要指出哪些是占位符。
- `init.sh` 不预置任何 MCP/资产变量；新增资产时再按占位符追加。变量未定义或为空时，
  `deploy.sh` / `gen-skills.sh` 在预检阶段报错中止（只检查所选资产实际引用的变量）。
- 变量值按原样渲染（只展开 `~`、`$HOME`、`${HOME}`）；路径值请写绝对路径或 `~/...`。
- 凭证同样通过 `__VAR__` 渲染进部署目标，或由 MCP 的 `env`/`headers` 用 `${ENV}` 引用 Groot
  进程环境；两种方式都不要把真实密钥写进仓库资产。

### 示例：某些可选 MCP 实现用到的变量

如果你使用 limbs 提供的 MCP 或 `api-proxy gen-skills`，对应模板会引用以下占位符；只有所选资产
里实际出现这些占位符时才需要在 `.groot-agent.yaml` 定义，技能本身不要求它们：

| 占位符 | 变量 | 含义 |
|--------|------|------|
| `__LIMBS_BIN__` | `LIMBS_BIN` | limbs 可执行文件绝对路径 |
| `__API_DIR__` | `API_DIR` | api-proxy 的 API 定义目录；`./ga deploy ... apis` 未定义时回退 `$GROOT_HOME/api`，但 MCP 参数引用 `__API_DIR__` 时必须显式定义 |
| `__CMD_ALLOWED_DIRS__` | `CMD_ALLOWED_DIRS` | cmd-exec 允许访问的目录（逗号分隔），每项必须位于工作区内 |

这三个路径写相对路径时按工作区根目录解析；其他自定义变量不做相对路径改写。

## 解析规则

- 配置为**扁平 YAML**：只支持顶层 `KEY: VALUE`，不支持嵌套、列表、锚点；支持整行注释与
  行内 `#` 注释（值里不要出现 `#`）；值可加单引号或双引号；`~`、`${HOME}`、`$HOME` 会展开。
- 除上述核心路径与 limbs 示例路径外，自定义变量请写绝对路径或 `~/...`。
- `.groot-agent.yaml` 是**唯一**的配置文件，已被 `.gitignore` 忽略，**只填本机**（含本机路径与
  `GROOT_API_KEY`，不要提交）；需要参考字段时看本文件或技能目录的
  `templates/groot-agent.example.yaml`（仅作模板示例，不会生成到工作区）。

## 首次初始化生成的文件

`init.sh` 在当前目录写出：

| 文件 | 说明 |
|------|------|
| `.groot-agent.yaml` | 唯一本机配置（仅核心字段 + 通用占位符说明）；已存在且无 `--force` 时保留原文件，只补齐其余生成物 |
| `ga` | 可执行入口命令，转发到技能目录 `scripts/`；内嵌技能目录默认路径 |
| `AGENTS.md`、`CLAUDE.md` | 带 `<!-- groot-agent-dev:start/end -->` 标记的工作区规则；已有文件保留原文并追加，重复运行不重复追加 |
| `.gitignore` | 追加 `.groot-agent.yaml`、`__pycache__/`、`*.py[cod]`、`.pytest_cache/`、`.env`、`.DS_Store`、`.superpowers/`（幂等） |

`init.sh` 不改 `$GROOT_HOME`、不创建 Agent 目录、不创建 `apis/`、不自动提交。

## 三种占位符（不要混淆）

| 写法 | 谁替换、何时 | 用途 |
|------|--------------|------|
| `__SOME_VAR__` 等 `__UPPER_SNAKE__` | `deploy.sh` / `gen-skills.sh` 按 `.groot-agent.yaml` 同名变量渲染 | 机器路径与随本机变化的值（部署时） |
| `${SOME_ENV}` | Groot 运行期展开 | 只用于 MCP 配置 `args`、`env`、`headers` 的值 |
| `$${SOME_ENV}` | limbs 自己（每次调用时） | 只出现在 `apis/*.json` 的 `auth` 与模板里引用凭证（仅 limbs） |

- 仓库资产里**不写机器路径**，一律用 `__VAR__`；变量未定义或为空时部署/生成在预检阶段中止。
- `command` 字段（stdio MCP）对机器相关可执行文件写 `__VAR__` 占位符；标准系统命令可直接写
  绝对路径（如 `/bin/sh`，配合 `args` 里的占位符）；Groot 不对 `command` 做环境变量展开。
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
- `GROOT_URL`、`GROOT_API_KEY`、`GROOT_SESSION`：冒烟脚本中环境变量优先于 `.groot-agent.yaml`。
- `eval "$(./ga env)"` 导出 `GROOT_HOME`、`GROOT_URL`，以及非空时的 `API_DIR`、`LIMBS_BIN` 与
  `GROOT_API_KEY`（stdout 是终端时不打印 Key 值）。
