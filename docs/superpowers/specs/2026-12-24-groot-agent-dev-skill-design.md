# groot-agent-dev 技能设计

- 日期：2026-12-24
- 状态：待批准
- 范围：`groot-agent-dev` 仓库（标准 Agent Skill）

## 一、功能设计

### 1. 意图与为什么

Groot 的 Agent 资产（`agent.md`、Skills、MCP 配置、api-proxy 的 API 定义）有一套苛刻且不直观的格式与运行期约束：`isActive` 不显式写 `true` 就不加载、`skills/` 热生效而 `agent.md`/`mcp/` 必须重启、api-proxy 的 URL 不接受占位符、全局 `API_DIR` 的任意凭证缺失都会让整个 api-proxy 起不来。把这些约束和一套可复用的工程化脚本封装成标准 Agent Skill 后，任意支持 Agent Skills 的 agent 在任意项目里安装本技能，就能在 Superpowers 流程下创建、调试、测试、发布、删除 Groot Agent，并为每个 Agent 产出人和 AI 都能照做部署与验收的使用手册。

### 2. 目标

- 一个可通过 `npx skills add zfd81/groot-agent-dev` 安装的标准技能，仓库形态与 `groot-plugin-dev` 一致：技能本体在 `skills/groot-agent-dev/`（含 `SKILL.md`、`references/`、`scripts/`、`templates/`），仓库根放 `README.md`、`_tests/` 与 `docs/superpowers/`。
- 技能自包含：`scripts/` 提供初始化、脚手架、部署、gen-skills、静态校验、冒烟、删除；`references/` 提供资产契约、工作流、手册规范、配置、MCP 手册；`templates/` 提供工作区配置、入口命令、工作区规则与各资产骨架。不依赖任何具体工程里已有的 Agent、MCP、API、脚本。
- 工作区靠 `.groot-agent.yaml` 定位（向上查找或 `GAGENTS_WORKSPACE` 指定），只需保留配置、`./ga` 入口与工作区规则；脚本全部在技能目录，升级技能即升级全部工作区。
- 强制 Superpowers 流程（brainstorming → writing-plans → TDD → systematic-debugging → verification-before-completion → requesting-code-review），与 `groot-plugin-dev` 一致。
- 每个 Agent 必须有 `<agent>/README.md` 使用手册，按固定骨架写，手册不随部署发布。
- 所有示例只使用通用占位（`<agent>`、`demo-agent`、`demo_api`），不出现任何具体工程的 Agent 名、API 名、密钥或机器路径。

### 3. 非目标 / 反目标

非目标：

- 不迁移、不引用 `gagents` 仓库里的 `researcher`、`weather`、`office-worker` 等历史 Agent 与 API。
- 不编写 Groot 平台或 limbs 本身的代码；上游源码只是只读参考。
- 不自动重启 Groot，不自动读写 `$GROOT_HOME` 下不属于部署目标的东西。
- 不替代 Superpowers 技能，只强制并配合使用。

反目标（文件存在也算失败）：

- 工作区或其他文件里出现真实密钥、机器绝对路径或上游具体 Agent 的资产。
- 技能安装后仍需先克隆某个"母仓库"才能运行。
- 部署/resolve 依赖工作区里有 `scripts/`、`tests/` 副本。
- 生成的 Agent 手册与实际资产不一致，或手册被部署进 `~/.groot/agents/<name>/`。

### 4. 约束

- 资产格式与运行期规则来自 Groot/limbs 官方行为：`agent.md` 非 `groot` 必须有 `description`、`agents` 不列自身/`groot`/未加载名；`SKILL.md` 位于 `skills/<name>/SKILL.md` 且 `name` 与目录一致；`mcp/*.json` 的 `isActive` 显式 `true`、`command` 用 `__VAR__` 占位符；`apis/*.json` 的 `${param}` 必须在 `parameters` 声明、`required` 与 `default` 不同时出现、认证用 `$${ENV}`；`gen-skills` 生成物带标记不得手改。
- 机器路径不写进仓库资产，统一放本机 `.groot-agent.yaml`（git 忽略），部署时渲染 `__UPPER_SNAKE__` 占位符；变量缺失或为空时预检中止。
- 凭证只经环境变量或本机 `.groot-agent.yaml` 传递，不进入仓库文件、README、日志示例。
- 部署为增量覆盖不删多余文件；Agent 根 `README.md` 排除不发布。
- 工作区规则写入 `AGENTS.md` 与 `CLAUDE.md`（不同 agent 读取其一），带标记可重复追加。

### 5. 方案

沿用 `groot-plugin-dev` 的成熟结构：技能自带全部脚本与知识，工作区只放本机配置、入口命令和规则（方案 A）。理由是用户要求"只做技能、每个项目都能用"：方案 B 把脚本复制进工作区会造成多份副本漂移；方案 C 不带脚本则新项目开箱不可用。

### 6. 设计

#### 6.1 技能仓库结构

与 `groot-plugin-dev` 相同的仓库布局，技能本体位于 `skills/groot-agent-dev/`：

```
groot-agent-dev/
├── README.md                # 仓库说明：安装（npx skills add zfd81/groot-agent-dev）、能力、目录结构、开发自测
├── CLAUDE.md                # 本仓库开发要求（可直接在 master 提交）
├── .gitignore
├── _tests/                  # 技能脚本的 pytest 测试（fake limbs / 临时工作区）
│   ├── conftest.py
│   └── test_*.py
├── docs/superpowers/{specs,plans}/
└── skills/groot-agent-dev/  # 技能本体（安装后就是这一个目录）
    ├── SKILL.md             # 入口：定位/初始化工作区、强制流程、场景、硬约束摘要
    ├── references/
    │   ├── agent-contract.md    # agent.md / SKILL.md / mcp / apis 格式与运行期行为
    │   ├── config.md            # .groot-agent.yaml 字段、占位符、环境变量、工作区发现
    │   ├── workflow.md          # 命令、部署、gen-skills、校验/冒烟分层、排错、清单
    │   ├── readme-spec.md       # Agent 使用手册固定骨架、必答问题、自检
    │   └── mcp-cookbook.md      # limbs 四种 MCP 模板与新增步骤
    ├── scripts/
    │   ├── _common.sh           # 定位工作区/技能目录、加载 .groot-agent.yaml、通用函数
    │   ├── init.sh              # 初始化工作区（询问本地 Groot 路径与 URL）
    │   ├── new-agent.sh         # 创建 Agent 骨架
    │   ├── deploy.sh            # 部署 Agent 与 apis，渲染占位符
    │   ├── gen-skills.sh        # 由 apis 生成 api-proxy Skill
    │   ├── check.sh             # 静态校验
    │   ├── smoke.sh             # 三层冒烟
    │   ├── remove-agent.sh      # 删除 Agent（默认只打印，--yes 执行）
    │   └── env.sh               # 输出可 eval 的环境变量
    └── templates/
        ├── ga                   # 工作区入口命令（分发到技能 scripts/）
        ├── groot-agent.example.yaml # 通用本机配置模板
        ├── workspace-rules.md   # 工作区规则（写入 AGENTS.md / CLAUDE.md）
        ├── agent.md             # agent.md 骨架
        ├── agent-readme.md      # 使用手册骨架
        ├── skill.md             # SKILL.md 骨架
        └── mcp-*.json           # api-proxy / cmd-exec / file-system / web-fetch 模板
```

#### 6.2 工作区布局与命令

工作区 = 含 `.groot-agent.yaml` 的目录（`GAGENTS_WORKSPACE` 可显式指定）：

```
<workspace>/
├── .groot-agent.yaml             # init 生成：本机配置（git 忽略）
├── groot-agent.example.yaml     # init 生成：可提交的模板（值为空/占位）
├── ga                       # init 生成：入口命令
├── AGENTS.md / CLAUDE.md    # init 生成或追加：带标记的工作区规则片段
├── .gitignore               # init 追加：.groot-agent.yaml 等条目（幂等）
├── apis/<api-name>.json     # 全局 api-proxy 定义（用 api-proxy 时才建）
├── <agent>/                 # new 生成：目录名即 Agent 名，一级目录含 agent.md 即 Agent
│   ├── agent.md
│   ├── README.md            # 使用手册（仓库侧，不部署）
│   ├── mcp/<name>.json
│   └── skills/<name>/SKILL.md
└── docs/superpowers/{specs,plans}/   # 写设计文档/计划时创建
```

**首次使用流程**（`SKILL.md` 第一步）：从当前目录向上查找 `.groot-agent.yaml`（或 `GAGENTS_WORKSPACE` 指定）；找不到时向用户确认本地 Groot 配置，在 `cwd` 运行 `bash <技能目录>/scripts/init.sh --groot-home ... --url ... --api-key ... --limbs-bin ... --api-dir ... --cmd-allowed-dirs ...`，由 `init.sh` 写出上表五个文件（`.groot-agent.yaml`、`groot-agent.example.yaml`、`ga`、`AGENTS.md`/`CLAUDE.md` 规则片段、`.gitignore` 条目）；已有 `.groot-agent.yaml` 时不重复初始化，覆盖需 `--force`，重复追加规则与 `.gitignore` 必须幂等且保留原文件内容。`init.sh` 不改 Groot 目录，不创建 Agent 目录（Agent 由 `./ga new <agent>` 创建）。

命令：`./ga new <agent>`、`./ga deploy [--dry-run] [agent...] [apis]`、`./ga gen-skills <agent> [api...]`、`./ga check [agent...]`、`./ga smoke [agent]`、`./ga remove <agent> [--yes]`、`./ga env`。

**对话驱动，不要求用户敲命令**：`SKILL.md` 的场景按用户意图组织（"创建一个 Agent…"、"改一下…"、"发布到本地 Groot 并验证"、"删掉…"），agent 命中技能后自行完成：定位/初始化工作区 → 用 Superpowers 讨论设计与计划 → 由 agent 通过 shell 调用 `./ga` 脚本建骨架、校验、部署、冒烟 → 提醒用户手工重启 Groot。`./ga` 与各脚本是确定性执行层，同时也是用户可手工复现、写进 Agent 手册和排错时直接运行的命令。

#### 6.3 配置（本地 Groot 路径与访问 URL）

`init.sh` 向用户确认本地 Groot 的三项核心配置并写入工作区 `.groot-agent.yaml`（git 忽略），与 `groot-plugin-dev` 的初始化体验一致：

| 变量 | 含义 | 初始化默认 |
|------|------|-----------|
| `GROOT_HOME` | 本地 Groot 工作目录（部署目标是 `$GROOT_HOME/agents/<name>`） | `~/.groot` |
| `GROOT_URL` | 本地 Groot 访问地址（部署后核对 `/web/health`、冒烟对话、手册示例都用它） | `http://localhost:8080` |
| `GROOT_API_KEY` | 调 `/chat/completions`、`/models` 的 Key（Web 界面创建） | 空 |

其余通用变量：`LIMBS_BIN`（limbs 可执行文件绝对路径）、`API_DIR`（api-proxy 配置目录，默认 `$GROOT_HOME/api`）、`CMD_ALLOWED_DIRS`（cmd-exec 白名单，设置时必须位于工作区内）。模板只含这些通用项；任意新增 `__VAR__` 只需在 `.groot-agent.yaml` 加同名变量，不改脚本。

本地发布与测试流程（写进 `references/workflow.md` 与 `SKILL.md`）：`./ga env` 导出 `GROOT_HOME`、`GROOT_URL`、`GROOT_API_KEY` → `./ga deploy <agent> [apis]` 发布到本地 Groot → 提醒用户重启 Groot → `./ga smoke <agent>` 用本地 URL 做健康/API/Web 三层验证 → 需要真实对话时用 `$GROOT_URL/chat/completions`。

#### 6.4 check.sh（静态校验）

无凭证可跑：识别 Agent 目录并校验命名；`agent.md` frontmatter；`skills/` 目录名/`name`/`description`/生成标记；`mcp/*.json` JSON 合法、`isActive` 显式 `true`、占位符写法、同 Agent 内 name 唯一；`apis/*.json` JSON 合法、字段、参数模板与 `parameters` 一致、`required`/`default` 互斥、`description` 长度；`README.md` 存在、骨架章节齐全、不得含密钥与机器路径；资产不得写死 `/Users/`、`/Volumes/` 等机器路径。分 PASS/FAIL 汇总，非零退出即失败。

#### 6.5 smoke.sh（三层冒烟）

1. 健康检查（免认证）：`/web/health`，MCP 无 `error`、`tools_count`、Skill 数。
2. API 层（`GROOT_API_KEY`）：`/models`、一次 `/chat/completions`。
3. Web 层（`GROOT_SESSION` Cookie）：`/web/tools`、`/web/skills`（带 `X-Agent-Name`）。
缺凭证的层明确标注跳过，不能当通过。

#### 6.6 验证方式

沿用 `groot-plugin-dev` 的仓库测试方式：`_tests/` 用 pytest + `fake_groot`（临时 `GROOT_HOME`、假 `limbs` 桩）测试技能脚本——`init` 生成物与幂等、`new` 命名与骨架、`deploy` 的 `--dry-run`/占位符渲染/缺失中止、`gen-skills` 过滤、`check` 正反例、`smoke` 缺凭证跳过、`remove` 默认不删。开发按 TDD 先写失败测试再实现脚本；`references/` 与 `templates/` 做静态审查（无具体工程资产、无密钥、无机器路径）。

## 二、迭代说明

- 初始设计；无历史差异。
