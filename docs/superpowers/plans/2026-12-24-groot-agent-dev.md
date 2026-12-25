# groot-agent-dev 技能实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `groot-agent-dev` 仓库实现标准 Agent Skill `groot-agent-dev`：任意支持 Agent Skills 的 agent 安装后，在任意工程目录中用 Superpowers 流程创建、修改、校验、部署、测试、删除本地 Groot 的 Agent 资产，并为每个 Agent 产出 `README.md` 使用手册。

**Architecture:** 仓库采用 `skills/groot-agent-dev/` 布局（`SKILL.md` + `references/` + `scripts/` + `templates/`），`npx skills add zfd81/groot-agent-dev` 可直接安装；工作区由 `.groot-agent.yaml` 标识，`init.sh` 生成配置、`./ga` 入口与工作区规则，脚本常驻技能目录；`_tests/` 用 pytest + 临时工作区/假 limbs/假 curl 测试 bash 脚本。

**Tech Stack:** Bash（macOS 自带 bash 3.2 兼容，不用关联数组/mapfile）、jq、curl、rsync、Python 3 + pytest（仅仓库测试）。

**Spec:** `docs/superpowers/specs/2026-12-24-groot-agent-dev-skill-design.md`

## Global Constraints

- 技能本体全部位于 `skills/groot-agent-dev/`，自包含；不得引用任何具体工程的 Agent 名、MCP 名、API 名、密钥或机器路径。
- 脚本 `#!/usr/bin/env bash` + `set -euo pipefail`，bash 3.2 兼容；`-h/--help` 退出 0；无参数给出用法并非 0 退出；错误信息中文写 stderr。
- 工作区 = 含 `.groot-agent.yaml` 的目录；`GAGENTS_WORKSPACE` 显式指定，否则从 `$PWD` 向上查找。
- `.groot-agent.yaml` 扁平 YAML（顶层 `KEY: VALUE`，忽略空行/整行注释，去引号与行内 `#`，展开 `~`、`${HOME}`、`$HOME`）；必需 `GROOT_HOME`、`GROOT_URL`；可选 `GROOT_API_KEY`、`LIMBS_BIN`、`API_DIR`（缺省 `$GROOT_HOME/api`）、`CMD_ALLOWED_DIRS`；任意其他键供 `__VAR__` 渲染。
- 占位符：`__UPPER_SNAKE__` 由部署/生成脚本按配置渲染；`${VAR}` 与 `$${VAR}` 不得被改写；`__VAR__` 对应变量缺失或为空时在预检阶段中止、不写任何目标文件。
- 部署目标 `$GROOT_HOME/agents/<name>/` 与 `$API_DIR`；增量覆盖不删除多余文件；Agent 根 `README.md` 不部署（`rsync --exclude '/README.md'`）。
- 不自动重启 Groot、不自动 git commit、不改 `.groot-agent.yaml` 以外的用户文件（`AGENTS.md`/`CLAUDE.md`/`.gitignore` 只幂等追加）。
- 校验与手册扫描不得输出真实密钥；示例一律 `<your-...>` 占位。
- `_tests/` 只用于仓库开发，不进入技能目录。

---

## File Structure

```text
groot-agent-dev/
├── CLAUDE.md
├── .gitignore
├── README.md
├── docs/superpowers/{specs,plans}/
├── _tests/
│   ├── conftest.py
│   ├── test_common.py
│   ├── test_init.py
│   ├── test_new_agent.py
│   ├── test_deploy.py
│   ├── test_gen_skills.py
│   ├── test_check.py
│   ├── test_smoke.py
│   ├── test_remove_agent.py
│   └── test_packaging.py
└── skills/groot-agent-dev/
    ├── SKILL.md
    ├── references/{agent-contract.md,config.md,workflow.md,readme-spec.md,mcp-cookbook.md}
    ├── scripts/{_common.sh,init.sh,new-agent.sh,deploy.sh,gen-skills.sh,check.sh,smoke.sh,remove-agent.sh,env.sh}
    └── templates/{ga,groot-agent.example.yaml,workspace-rules.md,agent.md,agent-readme.md,skill.md,mcp-api-proxy.json,mcp-cmd-exec.json,mcp-file-system.json,mcp-web-fetch.json}
```

---

### Task 1: 仓库骨架、`_common.sh` 与 `env.sh`

**Files:**
- Create: `CLAUDE.md`、`.gitignore`、`skills/groot-agent-dev/scripts/_common.sh`、`scripts/env.sh`、`_tests/conftest.py`、`_tests/test_common.py`

**Interfaces:**
- `_common.sh`（被 source，不直接执行）：导出 `scripts_dir`、`skill_dir`、`templates_dir`、`workspace_root`（`GAGENTS_WORKSPACE` 或向上找 `.groot-agent.yaml`，找不到报错退出 1）、`config_file`；`config_get KEY`（找到输出值返回 0，否则 1）；导出 `GROOT_HOME`、`GROOT_URL`、`GROOT_API_KEY`、`LIMBS_BIN`、`API_DIR`（空则 `$GROOT_HOME/api`）、`CMD_ALLOWED_DIRS`；缺 `GROOT_HOME` 或 `GROOT_URL` 报错退出 1；`shopt -u patsub_replacement` 防 bash 5.2 替换 `&`。
- `env.sh`：无参数；输出 `export GROOT_HOME=...`、`export GROOT_URL=...`、`export API_DIR=...`、非空时 `export LIMBS_BIN=...`；stdout 非终端时 `export GROOT_API_KEY=...`，是终端且 Key 非空时只打印注释行。
- `_tests/conftest.py`：常量 `REPO_ROOT`、`SKILL_DIR`、`SCRIPTS_DIR`；`run_script(script, *args, cwd, env=None, base_dir=None)`；fixture `skill_dir`、`ws`、`fake_groot`（临时 `GROOT_HOME` 目录含 `agents/`，返回 dict `groot_home`/`api_dir`）。

- [ ] **Step 1: 写 `CLAUDE.md` 与 `.gitignore`**（`CLAUDE.md` 写明直接在 `main` 开发；`.gitignore` 忽略 `.DS_Store`、`__pycache__/`、`.pytest_cache/`、`.superpowers/`）
- [ ] **Step 2: 写 `_tests/conftest.py` 与 `_tests/test_common.py`**：用例 `test_finds_workspace_upward`、`test_gagents_workspace_env_overrides`、`test_missing_config_errors`（stderr 含 `.groot-agent.yaml`）、`test_config_expands_home_quotes_and_strips_inline_comment`、`test_missing_required_keys_errors`（缺 `GROOT_URL`）、`test_api_dir_defaults_to_groot_home_api`、`test_env_sh_outputs_exports_and_hides_key_on_tty`（用 `script`/非 tty 两路或仅校验非 tty 输出）。
- [ ] **Step 3: 运行测试确认失败**：`python3 -m pytest _tests/test_common.py -q` → FAIL（脚本不存在）。
- [ ] **Step 4: 实现 `_common.sh` 与 `env.sh`**，使全部用例通过：`python3 -m pytest _tests/test_common.py -q` → PASS。
- [ ] **Step 5: Commit**：`git add CLAUDE.md .gitignore skills/groot-agent-dev/scripts/_common.sh skills/groot-agent-dev/scripts/env.sh _tests && git commit -m "feat: add workspace common lib and env command"`。

---

### Task 2: 工作区模板与 `init.sh`

**Files:**
- Create: `skills/groot-agent-dev/templates/{ga,groot-agent.example.yaml,workspace-rules.md}`、`skills/groot-agent-dev/scripts/init.sh`、`_tests/test_init.py`
- Modify: `_tests/conftest.py`（加 `fake_limbs` fixture：可执行假 limbs，记录参数并可创建输出）

**Interfaces:**
- `init.sh [--groot-home PATH] [--url URL] [--api-key KEY] [--limbs-bin PATH] [--api-dir PATH] [--cmd-allowed-dirs DIRS] [--skill-dir PATH] [--force]`：在当前目录初始化；默认 `~/.groot`、`http://localhost:8080`、空 Key/LIMBS_BIN、API_DIR=`<groot_home>/api`、CMD_ALLOWED_DIRS=当前目录；已有 `.groot-agent.yaml` 且无 `--force` 报错退出 1。
- 写出：`.groot-agent.yaml`（含全部键与注释头）、`groot-agent.example.yaml`（从模板复制，已存在不覆盖）、`ga`（替换 `@SKILL_DIR@` 为技能目录并 chmod +x）、`AGENTS.md` 与 `CLAUDE.md`（缺失则复制规则；已有则无标记时追加、有标记跳过，保留原文）、`.gitignore` 追加幂等条目（`.groot-agent.yaml`、`__pycache__/`、`*.py[cod]`、`.pytest_cache/`、`.env`、`.DS_Store`、`.superpowers/`）。
- `templates/ga`：定位技能目录顺序 `GROOT_AGENT_DEV_SKILL` → `~/.agents|~/.claude|~/.codex|~/.cursor|~/.gemini/skills/groot-agent-dev` → `~/.claude/plugins/cache/*/groot-agent-dev/*/skills/groot-agent-dev` → 内嵌 `@SKILL_DIR@`；分发 `new`、`deploy`、`gen-skills`、`check`、`smoke`、`remove`、`env`、`help`。

- [ ] **Step 1: 写 `_tests/test_init.py`**：`test_init_creates_workspace_files`（配置含传入值、ga 可执行且含技能路径、两个规则文件含 `<!-- groot-agent-dev:start/end -->`、gitignore 条目齐全、example 存在、不创建 Agent 目录）、`test_init_existing_config_requires_force`、`test_init_preserves_existing_rules_and_gitignore`（已有 `CLAUDE.md` 原文保留、追加一次；`--force` 重跑不重复追加）、`test_init_rejects_unknown_option`。
- [ ] **Step 2: 运行确认失败**：`python3 -m pytest _tests/test_init.py -q`。
- [ ] **Step 3: 写模板文件与 `init.sh`**（注意模板中不得出现除 `@SKILL_DIR@` 外的占位符语法冲突）。
- [ ] **Step 4: 运行通过**：`python3 -m pytest _tests/test_init.py _tests/test_common.py -q`。
- [ ] **Step 5: Commit**：`git add ... && git commit -m "feat: add workspace templates and init script"`。

---

### Task 3: `new-agent.sh` 与 Agent 骨架模板

**Files:**
- Create: `skills/groot-agent-dev/templates/{agent.md,agent-readme.md,skill.md,mcp-api-proxy.json,mcp-cmd-exec.json,mcp-file-system.json,mcp-web-fetch.json}`、`skills/groot-agent-dev/scripts/new-agent.sh`、`_tests/test_new_agent.py`

**Interfaces:**
- `new-agent.sh <name>`：校验 `^[A-Za-z][A-Za-z0-9_-]{0,30}$` 且 `name != groot`；工作区下同名目录已存在报错；创建 `<name>/agent.md`（替换 `@AGENT_NAME@`）、`<name>/README.md`（替换 `@AGENT_NAME@`）、`<name>/mcp/`、`<name>/skills/`；不连网、不动 Groot。README 骨架含 7 节固定标题。
- 模板替换用 `@AGENT_NAME@`（不得使用 `__UPPER__` 以免被部署渲染）。

- [ ] **Step 1: 写 `_tests/test_new_agent.py`**：`test_new_creates_skeleton`（文件/目录存在、README 含 7 节标题、agent.md frontmatter 有 description 占位）、参数化非法名（`1abc`、`groot`、`has.dot`、超过 31 字符、空）、`test_new_rejects_existing_dir`。
- [ ] **Step 2: 运行确认失败**。
- [ ] **Step 3: 写模板与 `new-agent.sh`**。MCP 模板覆盖四种 limbs MCP 的通用字段（`isActive: true`、占位符 `__LIMBS_BIN__`/`__API_DIR__`/`__CMD_ALLOWED_DIRS__`、`error_policy: "report"` 可选注释说明）。
- [ ] **Step 4: 运行通过**：`python3 -m pytest _tests/test_new_agent.py -q`。
- [ ] **Step 5: Commit**。

---

### Task 4: `deploy.sh`

**Files:**
- Create: `skills/groot-agent-dev/scripts/deploy.sh`、`_tests/test_deploy.py`

**Interfaces:**
- `deploy.sh [--dry-run|-n] [agent...] [apis]`：加载 `.groot-agent.yaml`；校验 `GROOT_HOME` 目录存在；`CMD_ALLOWED_DIRS` 非空时每项必须位于工作区内；预检所选 Agent 的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 与（指定 `apis` 时）`apis/*.json` 中的全部 `__VAR__` 已定义且非空，否则退出 1 且不写目标；`--dry-run` 只打印 rsync `--itemize-changes`（含排除 README）不写文件；实际部署 rsync 到 `$GROOT_HOME/agents/<name>/`（`--exclude '/README.md'`），再渲染目标中的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md`；`apis` 同步到 `API_DIR` 并渲染 `*.json`；未知 Agent 名或没有 Agent/apis 可部署时退出 1；完成后打印生效方式提示与健康检查 URL；不自动重启。

- [ ] **Step 1: 写 `_tests/test_deploy.py`**：`test_deploy_renders_mcp_agent_and_skills`、`test_deploy_keeps_source_placeholders_and_double_dollar`、`test_deploy_excludes_root_readme_but_keeps_skill_readme`、`test_deploy_only_selected_agent`、`test_deploy_apis_requires_flag_and_renders`、`test_deploy_missing_var_aborts_without_writes`、`test_deploy_empty_var_aborts`、`test_deploy_preserves_ampersand`、`test_deploy_dry_run_writes_nothing`、`test_deploy_rejects_cmd_allowed_dirs_outside_workspace`、`test_deploy_unknown_target_errors`。
- [ ] **Step 2: 运行确认失败**。
- [ ] **Step 3: 实现 `deploy.sh`**（复用 `_common.sh`；`render`/`preflight` 用 `content="${content//.../...}"` 在 `shopt -u patsub_replacement` 下）。
- [ ] **Step 4: 运行通过**：`python3 -m pytest _tests/test_deploy.py -q`。
- [ ] **Step 5: Commit**。

---

### Task 5: `gen-skills.sh`

**Files:**
- Create: `skills/groot-agent-dev/scripts/gen-skills.sh`、`_tests/test_gen_skills.py`

**Interfaces:**
- `gen-skills.sh <agent> [api_name...]`：校验 `<agent>/agent.md` 存在；`LIMBS_BIN` 非空且可执行否则报错退出 1；把 `apis/*.json` 的 `__VAR__` 渲染到临时目录（变量缺失/为空报错，源文件不改）；未给过滤名时渲染全部，给了则只保留匹配 `.name` 的 API 并校验未知名报错；调用 `"$LIMBS_BIN" api-proxy gen-skills --api-dir <tmp> --output-dir <workspace>/<agent>/skills --server-name api-proxy`；临时目录退出清理。

- [ ] **Step 1: 写 `_tests/test_gen_skills.py`**（用假 limbs 记录参数与 `--api-dir` 副本）：`test_gen_skills_filter_only_named`、`test_gen_skills_all_when_no_filter`、`test_gen_skills_unknown_api_fails`、`test_gen_skills_partial_unknown_fails`、`test_gen_skills_renders_placeholders_before_limbs`、`test_gen_skills_missing_limbs_errors`、`test_gen_skills_missing_var_errors`。
- [ ] **Step 2: 运行确认失败**。
- [ ] **Step 3: 实现 `gen-skills.sh`**。
- [ ] **Step 4: 运行通过**。
- [ ] **Step 5: Commit**。

---

### Task 6: `check.sh`

**Files:**
- Create: `skills/groot-agent-dev/scripts/check.sh`、`_tests/test_check.py`

**Interfaces:**
- `check.sh [agent...]`：加载配置；无参数校验所有一级目录含 `agent.md` 的 Agent 与 `apis/*.json`，给参数只校验指定 Agent（未知名报错）。逐项输出 `[PASS]/[FAIL] <说明>`，任一失败汇总后退出 1，全通过输出 `结果: 通过`。
- 校验项：Agent 命名（`^[A-Za-z][A-Za-z0-9_-]{0,30}$`、非 `groot`）；`agent.md` 有非空 `description`、`agents` 不含自身/`groot`；`skills/*/SKILL.md` 存在、frontmatter `name` 与目录一致且符合 `^[A-Za-z][A-Za-z0-9_-]{0,63}$`、`description` 非空；`mcp/*.json` JSON 合法、`name` 非空、同 Agent 唯一、`isActive` 为布尔 `true`、`type` ∈ `{stdio,sse,streamable_http}`、stdio 的 `command` 为 `__[A-Z][A-Z0-9_]*__` 占位符；`apis/*.json` JSON 合法、`name`/`url`/`description` 非空且 `description` ≤1024 字符、`method` 非空、`${param}` 均在 `parameters` 声明、`parameters` 每项有 `name`/`type`、`required` 与 `default` 不同时出现、`auth` 值不含单 `$` 参数引用（用 `$${VAR}` 或 `__VAR__` 外的普通值）；所有资产文件里的 `__VAR__` 在配置中已定义且非空；`README.md` 存在且 7 节标题齐全、不含密钥特征（`eyJ[A-Za-z0-9_-]{10,}`、`sk-[A-Za-z0-9]{10,}`、`[0-9a-fA-F]{24,}`）与机器路径（`/Users/`、`/Volumes/`）；资产文件不含机器路径。

- [ ] **Step 1: 写 `_tests/test_check.py`**：好样例通过；逐项参数化失败（缺 README、缺章节、README 含 JWT、README 含 `/Users/`、非法 Agent 名、缺 description、agents 含自身、skill name 不匹配、skill 目录缺 SKILL.md、mcp isActive 缺失/false、mcp 同名重复、mcp command 写绝对路径、mcp 未定义占位符、api `${q}` 未声明、api required+default 同现、api description 过长、api JSON 语法坏、未知 agent 参数）。
- [ ] **Step 2: 运行确认失败**。
- [ ] **Step 3: 实现 `check.sh`**（用 jq 做 JSON 校验与参数扫描；frontmatter 用 sed/awk）。
- [ ] **Step 4: 运行通过**。
- [ ] **Step 5: Commit**。

---

### Task 7: `smoke.sh`

**Files:**
- Create: `skills/groot-agent-dev/scripts/smoke.sh`、`_tests/test_smoke.py`

**Interfaces:**
- `smoke.sh [agent]`：加载配置，环境变量 `GROOT_URL`、`GROOT_API_KEY`、`GROOT_SESSION` 优先于配置；三层：① `GET /web/health`（无 MCP `error` 才算通过）；② 有 `GROOT_API_KEY` 时 `GET /models` 与 `POST /chat/completions`（带 `agent_name`）；③ 有 `GROOT_SESSION` 时 `GET /web/tools`、`GET /web/skills`（带 `X-Agent-Name`）。缺凭证的层打印 `跳过` 不算通过；任一层失败输出失败原因并退出 1；全通过输出 `结果: 通过`。依赖 `jq`、`curl`。

- [ ] **Step 1: 写 `_tests/test_smoke.py`**（conftest 增加假 `curl` 桩，可按参数回放 JSON 与状态码）：`test_smoke_all_layers_pass`（三层全过，`GROOT_SESSION` 与 `GROOT_API_KEY` 均传）、`test_smoke_skips_without_credentials`（无 Key 无 Session 仍通过第一层并标明跳过）、`test_smoke_health_mcp_error_fails`、`test_smoke_api_non_200_fails`、`test_smoke_web_layer_uses_agent_header`。
- [ ] **Step 2: 运行确认失败**。
- [ ] **Step 3: 实现 `smoke.sh`**。
- [ ] **Step 4: 运行通过**。
- [ ] **Step 5: Commit**。

---

### Task 8: `remove-agent.sh`

**Files:**
- Create: `skills/groot-agent-dev/scripts/remove-agent.sh`、`_tests/test_remove_agent.py`

**Interfaces:**
- `remove-agent.sh <name> [--yes]`：校验名称与 `name != groot`； `<workspace>/<name>` 必须存在且含 `agent.md`；默认只打印将删除的工作区目录与 `$GROOT_HOME/agents/<name>`、提醒手工清理全局 `apis/` 与重启 Groot，不删除任何文件；`--yes` 才删除两处（存在才删）；不删 `apis/`。

- [ ] **Step 1: 写 `_tests/test_remove_agent.py`**：`test_remove_default_only_prints`、`test_remove_yes_deletes_workspace_and_runtime`、`test_remove_rejects_non_agent_dir`、`test_remove_rejects_invalid_or_groot_name`、`test_remove_missing_runtime_ok`。
- [ ] **Step 2: 运行确认失败**。
- [ ] **Step 3: 实现 `remove-agent.sh`**。
- [ ] **Step 4: 运行通过**。
- [ ] **Step 5: Commit**。

---

### Task 9: `SKILL.md`、`references/` 与仓库 `README.md`

**Files:**
- Create: `skills/groot-agent-dev/SKILL.md`、`references/{agent-contract.md,config.md,workflow.md,readme-spec.md,mcp-cookbook.md}`、`README.md`、`_tests/test_packaging.py`

**Interfaces:**
- `SKILL.md` frontmatter：`name: groot-agent-dev`；`description` 覆盖创建/修改/调试/测试/发布/删除 Groot Agent 的触发语；正文含：第一步定位/初始化工作区（`.groot-agent.yaml`、三项本地 Groot 配置 + limbs 配置、`init.sh` 调用）、动手前读 `references/`、强制 Superpowers 流程表与默认顺序、主要场景（创建/修改/新增 MCP/新增 API 与 gen-skills/删除/调试/同步手册）、脚本与参考文档索引、硬性约束摘要。
- `references/readme-spec.md`：Agent 使用手册 7 节固定骨架（`## 1. 这是什么 / 什么时候用` … `## 7. 生效方式与常见故障`）、每节必答内容、写作规则（只写变量名与 `<your-xxx>` 占位、不写机器路径与密钥、仓库侧文档不部署）、自检清单。
- `references/agent-contract.md`：`agent.md`、`SKILL.md`、`mcp/*.json`、`apis/*.json` 格式与运行期行为（重启 vs 热生效、`error_policy`、委派）。
- `references/config.md`：`.groot-agent.yaml` 字段、占位符种类与渲染时机、环境变量、工作区发现。
- `references/workflow.md`：命令表、部署/gen-skills/check/smoke 流程与凭证分层、排错速查、发布前清单。
- `references/mcp-cookbook.md`：四种 limbs MCP 模板、新增 MCP 步骤、新增 `__VAR__` 方法。
- `README.md`：安装（`npx skills add zfd81/groot-agent-dev` / 手动软链）、前置条件、仓库结构、首次使用与日常对话示例、命令表、升级卸载、开发测试（`python3 -m pytest _tests -q`）。

- [ ] **Step 1: 写 `_tests/test_packaging.py`**：断言 `skills/groot-agent-dev/SKILL.md` 存在且 frontmatter `name: groot-agent-dev`、`description` 非空；`references/`、`scripts/`、`templates/` 文件清单齐全；技能与模板文件不含 `/Users/`、`/Volumes/`、`eyJ`、`sk-`、`researcher`、`weather`、`office-worker` 等具体工程痕迹；`SKILL.md` 含 `superpowers:brainstorming`、`init.sh`、`./ga`；`README.md` 含 `npx skills add zfd81/groot-agent-dev`。
- [ ] **Step 2: 运行确认失败**。
- [ ] **Step 3: 编写 `SKILL.md`、5 份 `references/`、`README.md`**（中文；不复制本仓库设计文档；内容来自 spec 与通用 Groot/limbs 规则）。
- [ ] **Step 4: 全量测试**：`python3 -m pytest _tests -q` → 全部 PASS。
- [ ] **Step 5: Commit**。

---

## Review Focus

- **占位符边界**：`${VAR}`、`$${VAR}`、URL 查询串含 `&`、值含 `/` 或 `&` 时渲染不得误改或挂死（任务 4 的 `test_deploy_keeps_source_placeholders_and_double_dollar`、`test_deploy_preserves_ampersand`、任务 5 的 `test_gen_skills_renders_placeholders_before_limbs`）。
- **预检失败零写入**：任何占位符未定义/为空、未知目标、`CMD_ALLOWED_DIRS` 越界时，目标是全新/未写状态（任务 4 `test_deploy_missing_var_aborts_without_writes`、`test_deploy_empty_var_aborts`、`test_deploy_rejects_cmd_allowed_dirs_outside_workspace`、`test_deploy_unknown_target_errors`）。
- **已有用户文件保护**：`init` 重跑不重复追加规则与 `.gitignore`，不丢 `CLAUDE.md` 原文；已有 `.groot-agent.yaml` 无 `--force` 不改（任务 2）。
- **README 是仓库侧文档**：部署结果不含 Agent 根 `README.md`，但 `skills/*/README.md` 不被误排除（任务 4）。
- **删除保护**：`remove` 默认零删除，非 Agent 目录与保留名拒绝（任务 8）。
- **技能无工程痕迹/密钥/机器路径**（任务 9 `test_packaging.py`）。
