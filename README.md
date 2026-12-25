# groot-agent-dev

Groot Agent 开发技能（标准 Agent Skill）。核心是
[`skills/groot-agent-dev/SKILL.md`](skills/groot-agent-dev/SKILL.md)，不依赖特定智能体：
任何支持 Agent Skills（`SKILL.md` + `scripts/` + `references/` + `templates/` 目录约定）的
agent 都可以使用。安装后即可在**任意工程目录**中用自然语言让 AI 配合 Superpowers 完成 Groot
Agent 的创建、修改、调试、测试、发布、删除，并维护 Agent 使用手册。

技能不依赖任何具体工程里的 Agent、MCP、API 或脚本；工作区由本机 `.groot-agent.yaml` 标识。

## 前置条件

- 本机已安装并运行本地 Groot（`/web/health` 可访问）。
- 使用 MCP 时填自己的 MCP 可执行文件/地址变量即可（通用 `mcp/*.json`，模板 `templates/mcp-generic.json`）；
  **limbs 是可选的**：只有使用 limbs 提供的 MCP（api-proxy / cmd-exec / file-system / web-fetch）
  或 `gen-skills` 时才需要安装 limbs（<https://gitee.com/moss81/limbs.git>，`make build` 产出
  `dist/limbs`）。不用外部 MCP 的 Agent 不需要安装 limbs。
- 本机有 `bash`、`rsync`、`jq`、`curl`、`python3`（`init.sh` 渲染入口命令与生成骨架用）。
- 所用 agent 已启用 Superpowers 或兼容技能集（如 `superpowers:brainstorming`、
  `superpowers:writing-plans`、`superpowers:test-driven-development` 等）。
- 调业务接口需要在 Groot Web 界面「设置 → API Keys」创建 API Key；核对 `/web/tools`、
  `/web/skills` 需要浏览器登录后的 Web 会话 Cookie。

## 安装

```bash
npx skills add zfd81/groot-agent-dev
```

也可以手动软链或复制到所用 agent 的技能目录（常见位置：`~/.agents/skills/groot-agent-dev`、
`~/.claude/skills/groot-agent-dev`、`~/.codex/skills/groot-agent-dev`、
`~/.cursor/skills/groot-agent-dev`、`~/.gemini/skills/groot-agent-dev`）：

```bash
git clone https://github.com/zfd81/groot-agent-dev.git
mkdir -p ~/.agents/skills
ln -s "$PWD/groot-agent-dev/skills/groot-agent-dev" ~/.agents/skills/groot-agent-dev
```

技能目录自包含：`SKILL.md`、`scripts/`、`references/`、`templates/`。升级用
`npx skills update groot-agent-dev` 或重新复制/更新软链；工作区文件（`.groot-agent.yaml`、`./ga`、
Agent 目录、`apis/`）不受影响。卸载用 `npx skills remove groot-agent-dev` 或删除技能目录。

## 首次使用

在任意工程目录（或新建目录）对 AI 说：

> 我要创建一个叫 xxx 的 Groot Agent，作用是……

首次使用技能会定位或初始化工作区：确认本地 Groot 的 `GROOT_HOME`（默认 `~/.groot`）、
`GROOT_URL`（默认 `http://localhost:8080`）、`GROOT_API_KEY`。其他变量不预置、没有固定清单：
资产里每出现一个 `__VAR__` 占位符，就在本机 `.groot-agent.yaml` 追加同名 `KEY: VALUE`（变量名与取值
由该 MCP/资产决定）。然后 `init.sh` 生成：

| 文件 | 说明 |
|------|------|
| `.groot-agent.yaml` | 唯一的本机配置（git 忽略）：本地 Groot 路径、访问 URL、Key 等 |
| `ga` | 工作区入口命令，转发到技能目录 `scripts/` |
| `AGENTS.md`、`CLAUDE.md` | 带标记的工作区规则片段（已有文件保留原文并追加） |
| `.gitignore` | 追加 `.groot-agent.yaml` 等条目（幂等） |

之后 AI 按 Superpowers 流程与你讨论设计、写计划、建骨架、实现、校验、部署，并提醒你重启 Groot。

## 工作区目录结构

```text
<工程目录>/
├── .groot-agent.yaml               # 本机配置（git 忽略）
├── ga                         # 入口命令
├── AGENTS.md / CLAUDE.md      # 工作区规则片段
├── apis/<api-name>.json       # 可选：limbs api-proxy 的全局 API 定义（仅用 limbs 时）
├── <agent>/                   # 一级目录含 agent.md 即 Agent，目录名即 Agent 名
│   ├── agent.md               # Agent 定义：frontmatter + 系统提示词
│   ├── README.md              # 使用手册（7 个核心章节，不随部署发布）
│   ├── mcp/<name>.json        # 该 Agent 的 MCP 配置
│   └── skills/<name>/SKILL.md # Skill
└── docs/superpowers/{specs,plans}/   # 设计文档与实施计划
```

部署后对应本机 Groot：`$GROOT_HOME/agents/<agent>/` 与 `API_DIR`。

## 常用命令（工作区根）

```bash
./ga new <agent>                             # 创建 Agent 骨架
./ga check [agent...]                        # 静态校验资产、手册与 API 定义（无凭证）
./ga gen-skills <agent> [api_name...]        # 可选（需 limbs）：由 apis/*.json 生成 api-proxy Skill
./ga deploy --dry-run <agent> [apis]         # 预览
./ga deploy <agent> [apis]                   # 部署到本地 Groot（之后手动重启 Groot）
./ga smoke [agent]                           # 三层冒烟：健康检查 / API / Web
./ga remove <agent> [--yes]                  # 删除 Agent（默认只打印）
eval "$(./ga env)"                           # 导出 GROOT_HOME / GROOT_URL / API_DIR 等
```

AI 会自动替你运行这些命令；用户只需在对话中提需求，并在需要重启 Groot、创建 API Key 时配合。

## 部署 Agent 详细步骤

开发完成（`./ga check` 通过）后，在**工作区根目录**按下列步骤部署到本地 Groot：

```bash
# 1) 确认本机配置 .groot-agent.yaml（不存在时先初始化工作区）
bash <技能目录>/scripts/init.sh \
  --groot-home ~/.groot --url http://localhost:8080 --api-key ""
# 编辑 .groot-agent.yaml：确认 GROOT_HOME、GROOT_URL、GROOT_API_KEY；
# 资产（mcp/*.json、agent.md、skills/*、apis/*.json）里每个 __VAR__ 占位符都要有同名变量

# 2) 静态校验（无凭证）
./ga check <agent>

# 3) 若使用了 apis/*.json 且改过 API 定义，先重新生成 api-proxy Skill（需 limbs）
# ./ga gen-skills <agent> <api_name...>

# 4) 部署预演，不写文件
./ga deploy --dry-run <agent> [apis]

# 5) 正式部署（Agent → $GROOT_HOME/agents/<agent>/；带 apis 时同步到 API_DIR 并渲染占位符）
./ga deploy <agent> [apis]
```

预期：`./ga check` 输出 `结果: 通过`；`--dry-run` 只显示预览清单（Agent 根级 `README.md` 不在清单中）；
正式部署输出 `已部署 Agent: <agent>`（涉及 apis 时还有 `已同步 apis -> ...`）。

```bash
# 6) 重启 Groot（agent.md / mcp/ / apis/ 只在启动时读取；skills/ 下一次请求即生效，无需重启）
#    先确认没有正在进行的对话。方式 A（推荐）：Web 界面 $GROOT_URL/ui/ → 设置 → 集群管理 → 重启
#    方式 B：命令行重启本机监督模式实例
groot -p 8080 status                       # 查看状态与工作进程 PID
kill -TERM <监督进程 PID>                  # 工作进程的父进程即监督进程，等待旧进程退出
# 按平时方式重新启动 Groot（例如）
groot
until curl -s "$GROOT_URL/web/health" | jq -e '.status == "healthy"' >/dev/null; do sleep 1; done

# 7) 验证：健康检查 / 冒烟 / 真实对话（凭证用环境变量传入，不写进仓库）
eval "$(./ga env)"
curl -s "$GROOT_URL/web/health" | jq '.status'
GROOT_API_KEY=<your-groot-api-key> GROOT_SESSION=<cookie> ./ga smoke <agent>
curl -s "$GROOT_URL/chat/completions" \
  -H "Authorization: Bearer <your-groot-api-key>" \
  -H "Content-Type: application/json" \
  -d '{"user":"manual-verify","agent_name":"<agent>","messages":[{"role":"user","content":"你好"}]}' \
  | jq -r '.choices[0].message.content'
```

注意：

- 技能脚本只负责写部署目标，**不自动重启 Groot、不自动 git commit**；重启前会先提醒/确认。
- `./ga deploy` 增量覆盖，不删除目标目录里多出来的文件；运行目录若存在旧的 Agent 根级 `README.md` 需人工删除。
- 缺少凭证时冒烟会标注「跳过」，跳过不等于通过；`./ga check`、`./ga smoke` 的完整行为见
  [`references/workflow.md`](skills/groot-agent-dev/references/workflow.md)。

## 技能目录结构

```text
skills/groot-agent-dev/
├── SKILL.md                   # 技能入口：工作区定位/初始化、Superpowers 流程、场景与约束
├── references/
│   ├── config.md              # .groot-agent.yaml、占位符、环境变量、init 生成文件
│   ├── agent-contract.md      # agent.md / SKILL.md / mcp / apis 格式与运行期行为
│   ├── workflow.md            # 命令、部署、gen-skills、校验、冒烟、排错、清单
│   ├── readme-spec.md         # Agent 使用手册规范（7 个核心章节、写作规则、自检）
│   └── mcp-cookbook.md        # 通用 MCP 配置步骤（含可选 limbs 模板）
├── scripts/
│   ├── _common.sh             # 工作区/配置解析、占位符预检与渲染
│   ├── init.sh                # 初始化工作区
│   ├── new-agent.sh           # 创建 Agent 骨架
│   ├── deploy.sh              # 部署 Agent 与 apis
│   ├── gen-skills.sh          # 可选（需 limbs）：生成 api-proxy Skill
│   ├── check.sh               # 静态校验
│   ├── smoke.sh               # 三层冒烟
│   ├── remove-agent.sh        # 删除 Agent
│   └── env.sh                 # 输出环境变量
└── templates/                 # ga、配置模板、规则片段、agent/README/SKILL、通用 MCP 与 limbs MCP 骨架
```

## 开发与测试（本仓库）

仓库测试位于 `_tests/`，用 pytest + 临时工作区 / 假 limbs / 假 curl 覆盖全部脚本：

```bash
python3 -m pytest _tests -q
```

开发约定见 [`CLAUDE.md`](CLAUDE.md)；设计与计划在 `docs/superpowers/`。

## 范围边界

- 本技能负责 Agent 资产（`agent.md`、Skills、MCP 配置、使用手册；使用 limbs 时还包括 api-proxy
  的 API 定义）；**不负责 Python 插件开发**（插件技能是 `groot-plugin-dev`）。
- **不默认绑定 limbs**：MCP 配置是 Groot 通用格式（任意 `stdio`/`sse`/`streamable_http`），
  `command` 用 `__VAR__` 占位符或标准系统命令（如 `/bin/sh`），远程类型用 `baseUrl`；limbs 仅作为可选的现成 MCP 实现与 `gen-skills` 命令提供。
- 技能只写工作区文件与部署目标，不自动重启 Groot、不自动 git commit。
- 冒烟脚本验证平台链路与资产加载；回答质量需要真实对话回归。
