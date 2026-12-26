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
- 本机有 `bash`、`rsync`、`jq`、`curl`、`python3`（`init.sh` 渲染入口命令与生成骨架用）；
  支持 macOS / Linux 环境。
- 使用 `npx skills` 安装时需要 Node.js / `npx`；手动安装需要 `git`。
- 所用 agent 已启用 Superpowers 或兼容技能集（如 `superpowers:brainstorming`、
  `superpowers:writing-plans`、`superpowers:test-driven-development` 等；未安装时按所用 agent
  的技能/插件机制安装，例如 Claude Code 可装 `superpowers@claude-plugins-official`）。
- 调业务接口需要在 Groot Web 界面「设置 → API Keys」创建 API Key；核对 `/web/tools`、
  `/web/skills` 需要浏览器登录后的 Web 会话 Cookie。

## 安装、升级与卸载

### 安装

用 [skills](https://github.com/vercel-labs/skills) CLI 安装（推荐全局安装，任意工程都能用）：

```bash
# 全局安装到用户级技能目录（推荐），按提示选择要安装到的 agent
npx skills add zfd81/groot-agent-dev -g

# 只想安装在当前工程（项目级）时：
# npx skills add zfd81/groot-agent-dev -p

npx skills list                              # 确认已安装
```

安装后在所用 agent 中新开一个会话即可加载本技能。安装后如果 AI 没有主动识别，可以在需求里
明确说“使用 `groot-agent-dev` 技能”。

也可以手动安装（git clone 后软链/复制到所用 agent 的技能目录，常见位置：`~/.agents/skills/groot-agent-dev`、
`~/.claude/skills/groot-agent-dev`、`~/.codex/skills/groot-agent-dev`、
`~/.cursor/skills/groot-agent-dev`、`~/.gemini/skills/groot-agent-dev`）：

```bash
git clone https://github.com/zfd81/groot-agent-dev.git
mkdir -p ~/.agents/skills
ln -s "$PWD/groot-agent-dev/skills/groot-agent-dev" ~/.agents/skills/groot-agent-dev
```

技能目录自包含：`SKILL.md`、`scripts/`、`references/`、`templates/`。工作区入口 `./ga` 会自动定位
已安装的技能目录（`GROOT_AGENT_DEV_SKILL` → 常见技能目录 → Claude 插件缓存 → 内嵌路径）。
下文命令里的 `<技能目录>` 指已安装的技能目录（如 `~/.agents/skills/groot-agent-dev`），也可以
通过环境变量 `GROOT_AGENT_DEV_SKILL=<路径>` 显式指定；如果技能装在非常规目录，设置该变量即可。

### 升级

```bash
npx skills update groot-agent-dev -g         # 只升级本技能（全局安装时）
# 或更新全部已安装技能
npx skills update

# 手动安装（软链/复制自 git 仓库）时，在仓库里拉取最新代码即可：
# git -C <groot-agent-dev 克隆目录> pull --ff-only
```

升级只更新技能本身的脚本、参考文档与模板：

- 已有工作区的 `.groot-agent.yaml`、`./ga`、各 Agent 源文件、`docs/` 不受影响；部署到 Groot 的
  Agent 也不会自动变化。
- 新的骨架/模板只对之后新建的 Agent 生效；已有 Agent 建议升级后跑一次 `./ga check`，按需修改再
  `./ga deploy`。
- 如果升级后技能目录位置变了（或用了非常规安装目录），重新运行一次 `init.sh`（会保留已有
  `.groot-agent.yaml`，只补齐 `./ga` 与规则）或设置 `GROOT_AGENT_DEV_SKILL`。
- 已有工作区的 `AGENTS.md`/`CLAUDE.md` 规则块**不会**随升级自动刷新（`init.sh` 只在文件没有标记块
  时追加）；如需同步最新规则，删除旧的 `<!-- groot-agent-dev:start -->` 到
  `<!-- groot-agent-dev:end -->` 之间内容后重跑 `init.sh`，或按技能目录
  `templates/workspace-rules.md` 手工更新（保留块外原文）。

### 卸载

```bash
npx skills remove groot-agent-dev             # 或直接删除技能目录 / 软链
```

卸载技能只删除技能本身，不会删除你的工程和已部署的 Agent：

- 工作区里的 `.groot-agent.yaml`、`./ga`、`AGENTS.md`/`CLAUDE.md` 规则、Agent 源文件与 `docs/`
  仍在；但 `./ga` 会因找不到技能目录而无法继续使用，不再需要的可自行删除。
- 已部署到 `$GROOT_HOME/agents/<agent>/` 的 Agent 继续留在 Groot 中运行。如果希望一并清理，
  先在卸载前运行 `./ga remove <agent> --yes`；卸载后则手工删除 `$GROOT_HOME/agents/<agent>/` 并重启
  Groot。
- `.gitignore` 里追加的条目可以保留，不影响工程。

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

每个 Agent 目录都会维护一份 `README.md` 使用手册（7 个核心章节：是什么、前置依赖、包含资产、
配置、部署步骤、验证、生效方式与常见故障），供人和 AI 照着部署、验证与排错；它是仓库侧文档，
不随部署发布。

## 使用流程与典型对话

技能加载后，你只需要用自然语言提需求；AI 会按 Superpowers 流程完成（凡能用 Superpowers 的必须
使用对应技能，不得跳过；不得随意添加或修改需求与已确认设计/计划之外的内容）：

1. **澄清与设计**：用 `brainstorming` 明确边界与工具选型；设计文档写入 `docs/superpowers/specs/`。
2. **写计划**：用 `writing-plans` 把实现、校验、部署、手册步骤写入 `docs/superpowers/plans/`。
3. **创建/修改资产**：`./ga new` 建骨架，写 `agent.md`、`skills/`、`mcp/`、`apis/`（按需）与 `README.md`。
   需要引用其他 Agent 时只在 `agent.md` frontmatter 的 `agents` 列出可委派 Agent（不需要委派时写
   `agents: []`，不要省略该键）；正文不写调用方式、委派名单或「委派要求」。
4. **校验与测试**：`./ga check` 静态校验；需要脚本/校验器时按 TDD 开发；改 UI/API 后回归。
5. **部署与验证**：`./ga deploy`，在你确认后重启 Groot，`./ga smoke` 并做真实对话。
6. **同步手册**：每次改动 Agent 资产、MCP、API、配置变量或部署方式，都同步更新 `<agent>/README.md`。

你需要配合提供的信息很少：需求目标、要使用的 MCP 位置与文档（如果有）、本机 Groot 的
`GROOT_HOME` / `GROOT_URL` / `GROOT_API_KEY`，以及重启 Groot 的确认。

常见说法示例：

- 创建：“用 `groot-agent-dev` 创建一个叫 `my-agent` 的 Groot Agent，作用是……”
- 修改：“修改 `my-agent`：调整……，并让它支持……，改完校验、部署并更新使用手册。”
- 接入 MCP：“给 `my-agent` 加一个 MCP，位置是 `<可执行文件/仓库>`，文档是 `<地址>`。”
  （AI 会读文档自行判断哪些值需要占位符并告诉你 `.groot-agent.yaml` 要补哪些变量。）
- 校验与发布：“校验 `my-agent`，部署到本地 Groot，跑冒烟和真实对话。”
- 删除：“删除 `my-agent` Agent。”（AI 会先打印将删除的路径，确认后再执行。）

## 工作区目录结构

```text
<工程目录>/
├── .groot-agent.yaml           # 本机配置（git 忽略）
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

部署后对应本机 Groot：`$GROOT_HOME/agents/<agent>/`；使用 `apis/` 时同步到 `API_DIR`
（未配置时回退 `$GROOT_HOME/api`）。

`<agent>/README.md` 是该 Agent 的使用手册，给人和 AI 照着部署、验证、排错；改资产/配置/部署方式后
必须同步更新（手册与实际不一致按缺陷处理）。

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

## 删除 Agent

```bash
./ga remove <agent>          # 只打印将删除的工作区目录与部署目标路径，不删除
./ga remove <agent> --yes    # 删除工作区 <agent>/ 与 $GROOT_HOME/agents/<agent>/
```

- 删除前请确认 Agent 名；`groot` 与非法名会被拒绝。删除不可恢复，必要时先备份工作区。
- 不会自动删除全局 `apis/*.json`：不再使用的 API 定义请手工清理，并重新部署或清理 `API_DIR`。
- 删除后重启 Groot，使运行中的 Agent 列表更新；`skills/` 的删除也遵循 Groot 规则。

## 常见问题

| 现象 | 处理 |
|------|------|
| AI 没识别到技能 | 确认已安装且新开了会话；在需求中明确提到 `groot-agent-dev` 技能 |
| 部署后调用返回 `unknown_agent` / 仍是默认 Agent | `agent.md` 只在启动时读取：重启 Groot 后再试，并确认请求带 `agent_name` |
| `/chat/completions` 或 `/models` 返回 401 | 检查 `GROOT_API_KEY` 是否有效、是否放进环境变量或本机 `.groot-agent.yaml` |
| `/web/tools`、`/web/skills` 返回 401 | 这两个接口需要 Web 登录 Cookie（`GROOT_SESSION`），API Key 不能替代 |
| 部署报 `未定义的配置变量` / `配置变量为空` | 在 `.groot-agent.yaml` 补齐资产实际用到的 `__VAR__` 同名变量；不要把密钥写入仓库 |
| `/web/health` 中某 MCP 有 `error` 或 `tools_count: 0` | 看错误信息：检查 MCP 的 `command` 是否渲染为可执行路径、配置变量是否为空、远端服务是否可达；改完重启 Groot |
| 冒烟显示 `部分通过（跳过 N 层）` | 对应层缺凭证：设置 `GROOT_API_KEY` 或 `GROOT_SESSION`；跳过不等于通过 |
| 提示不在 Groot Agent 工作区 | 在工程根运行 `init.sh` 初始化，或设置 `GAGENTS_WORKSPACE` 指向含 `.groot-agent.yaml` 的目录 |
| 修改后配置不生效 | `.groot-agent.yaml` 改动后重新 `./ga deploy`；`agent.md`/`mcp/`/`apis/` 改动后重启 Groot；`skills/` 下一次请求即生效 |

更多校验/部署细节见技能目录下 `references/workflow.md`。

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

## 范围边界

- 本技能负责 Agent 资产（`agent.md`、Skills、MCP 配置、使用手册；使用 limbs 时还包括 api-proxy
  的 API 定义）；**不负责 Python 插件开发**（插件技能是 `groot-plugin-dev`）。
- **不默认绑定 limbs**：MCP 配置是 Groot 通用格式（任意 `stdio`/`sse`/`streamable_http`），
  `command` 用 `__VAR__` 占位符或标准系统命令（如 `/bin/sh`），远程类型用 `baseUrl`；limbs 仅作为可选的现成 MCP 实现与 `gen-skills` 命令提供。
- 技能只写工作区文件与部署目标，不自动重启 Groot、不自动 git commit。
- 冒烟脚本验证平台链路与资产加载；回答质量需要真实对话回归。
