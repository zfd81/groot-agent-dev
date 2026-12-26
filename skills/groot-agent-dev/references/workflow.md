# 开发、校验、部署与排错流程

## 命令总览（工作区根 `./ga`）

| 命令 | 底层脚本 | 作用 |
|------|----------|------|
| `./ga new <agent>` | `new-agent.sh` | 建骨架：`agent.md`、`README.md`、`mcp/`、`skills/` |
| `./ga deploy [--dry-run] [元素...]` | `deploy.sh` | 同步 Agent → `$GROOT_HOME/agents/<agent>/`，指定 `apis` 时同步 `apis/` → `API_DIR`；渲染 `__VAR__` |
| `./ga gen-skills <agent> [api...]` | `gen-skills.sh` | **可选（需 limbs）**：渲染 `apis/*.json` 并调用 `limbs api-proxy gen-skills` |
| `./ga check [agent...]` | `check.sh` | 静态校验资产、使用手册与 API 定义（无凭证） |
| `./ga smoke [agent]` | `smoke.sh` | 三层冒烟：健康检查 / API / Web |
| `./ga remove <agent> [--yes]` | `remove-agent.sh` | 删除 Agent（默认只打印，`--yes` 执行） |
| `./ga env` | `env.sh` | 输出可 eval 的环境变量 |

`./ga` 只做分发；脚本位于技能目录 `scripts/`。工作区由 `.groot-agent.yaml` 标识（向上查找，或
`GAGENTS_WORKSPACE` 指定）。

## Superpowers 强制流程

开发和修改中凡能用 Superpowers 的必须使用对应技能，不得跳过或自行替代；不得随意添加或修改
需求与已确认设计/计划之外的内容。顺序：需求澄清与设计 → 写实施计划 → TDD →
systematic-debugging（遇 bug/失败）→ verification-before-completion → 更新手册 →
requesting-code-review。子代理任务也要在提示里写明所用技能；技能未安装时提示用户在所用 agent
中安装 Superpowers，不得绕过。工作区规则已写入 `AGENTS.md` 与 `CLAUDE.md`，本目录新会话也遵守。

## 1. 初始化工作区

用户首次在某目录使用技能时：

1. 向上找 `.groot-agent.yaml`；找到则直接读取。
2. 找不到时向用户确认：`GROOT_HOME`（默认 `~/.groot`）、`GROOT_URL`（默认
   `http://localhost:8080`）、`GROOT_API_KEY`（可空，Web 界面创建）。
3. 在当前目录运行 `bash <技能目录>/scripts/init.sh --groot-home ... --url ... --api-key ...`，
   写出 `.groot-agent.yaml`（唯一本机配置，字段参考技能目录 `templates/groot-agent.example.yaml`）、`ga`、
   `AGENTS.md`/`CLAUDE.md` 规则片段与 `.gitignore` 条目。已有 `.groot-agent.yaml` 时保留原配置，只补齐
   `ga`、规则与 `.gitignore`（可用于接入已有工作区；覆盖配置需 `--force`）。
   `.groot-agent.yaml` 只含核心字段；**MCP/资产变量不预置、无固定清单**：写资产时每出现一个
   `__VAR__` 占位符，就在 `.groot-agent.yaml` 追加同名 `KEY: VALUE`（变量名与取值由该 MCP/资产决定）。
4. `init.sh` 不改 `$GROOT_HOME`、不建 Agent 目录、不创建 `apis/`、不自动提交。

## 2. 创建 Agent

1. `brainstorming`：定边界（解决什么、不解决什么、输入输出形态；只是某条流程优先做成 Skill）；
   选工具（知识/流程用 Skill；需要外部能力时用自定义 MCP（通用 `mcp/*.json`），可选地使用
   limbs 的 `api-proxy` 代理固定 HTTP 接口；能用现有工具组合解决的不新增 MCP）；
   定是否拆分多 Agent 与委派范围（委派范围只写进 `agent.md` frontmatter 的 `agents`；不需要委派时
   显式写 `agents: []`，不要省略该键）。**不用外部 MCP 的 Agent 不需要安装 limbs。**
2. `writing-plans`：拆设计文档、骨架、实现、校验、部署、冒烟、手册步骤。设计文档写
   `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`，计划写 `docs/superpowers/plans/`。
3. `./ga new <agent>` 建骨架；按 `agent-contract.md` 写 `agent.md`、`skills/<name>/SKILL.md`。
   委派只在 `agent.md` frontmatter 的 `agents` 声明；**正文禁止写委派内容**：`call_agent`、
   `agent_name`/`task` 参数、可委派名单、按场景路由说明、调用步骤或「委派要求」——Groot 会在有
   可委派对象时自动挂载工具并追加委派说明，重复写会诱导模型输出错误内容。正文只写自身职责、
   工作步骤、输出格式、约束与结果整合规则。
4. 需要 MCP 时按 `mcp-cookbook.md`：通用 MCP 写 `<agent>/mcp/<name>.json`（模板
   `templates/mcp-generic.json`）；远程 MCP 用 `baseUrl` 并加 `headers`（模板
   `templates/mcp-remote.json`）。**由你读 MCP 文档/`--help`/源码判定**哪些值是机器路径/凭证
   （写成 `__VAR__` 并在 `.groot-agent.yaml` 加同名变量；凭证也可在 `args`/`env`/`headers` 用 `${ENV}`）
   、哪些是固定常量（直接写死）；标准系统命令可直接写 `/bin/sh`。用户只给 MCP 位置与文档，
   不需要指认哪里要占位符；判定结果写进设计文档与手册第 4 节。
5. 可选（仅使用 limbs api-proxy 时）：写 `apis/<name>.json`，`./ga gen-skills <agent> <api_name...>`
   生成 Skill（生成物不得手改），并在 Agent 的 `mcp/api-proxy.json` 配置 api-proxy。
6. `./ga check <agent>` 通过。
7. 按 `readme-spec.md` 写完 `<agent>/README.md`（7 个核心章节，可额外加节），再跑一次 `./ga check`。
8. `./ga deploy <agent> [apis]`；提醒用户**重启 Groot**。
9. `./ga smoke <agent>`；有 Key 时再跑一次真实对话；未执行的层如实说明。
10. `requesting-code-review` / `receiving-code-review` 处理评审意见；`verification-before-completion`
    核对证据后再宣称完成。

## 3. 修改 Agent / 新增 MCP / 新增 API（limbs 可选）

- 先读该 Agent 的 `README.md` 与相关资产；在 `docs/superpowers/specs/` 写/更新设计文档再动文件。
- 改 `agent.md` 或 `mcp/` → 部署后需重启 Groot；改 `skills/` → 下一次请求即生效。
- 若 `agent.md` 正文写了委派内容（`call_agent`、`agent_name`、`task`、可委派名单、按场景路由说明或
  「委派要求」段落），删掉这些内容，只保留 frontmatter 的 `agents` 与自身职责/工作步骤/输出/约束/
  结果整合规则；不需要委派时确认显式写了 `agents: []`。
- 改 `apis/*.json`（仅 limbs api-proxy）→ `./ga gen-skills <agent> <api_name...>` 重新生成 →
  `./ga deploy <agent> apis` → 重启 Groot。API 改名后手工删除旧 Skill 目录。
- 改动涉及的 README 章节同步更新；手册与实际资产不一致按缺陷处理。

## 4. 部署（`deploy.sh`）

```bash
./ga deploy --dry-run <agent> [apis]   # 只预览（rsync itemize-changes），不写文件
./ga deploy <agent> [apis]             # 部署指定 Agent；省略 Agent 部署全部（不含 apis）
./ga deploy <agent1> <agent2> apis     # 多 Agent + 全局 API
```

行为：

- 配置读取 `.groot-agent.yaml`；`GROOT_HOME` 不存在、`CMD_ALLOWED_DIRS` 不在工作区内则报错退出。
- 预检：所选 Agent 的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 以及（指定 `apis` 时）
  `apis/*.json` 里所有 `__VAR__` 必须已定义且非空；失败在写入前中止。
- 校验完再 rsync 到 `$GROOT_HOME/agents/<agent>/`（`--exclude '/README.md'` 只排除 Agent 根级
  README，`skills/*/README.md` 保留），随后渲染目标中的 `agent.md`、`mcp/*.json`、
  `skills/*/SKILL.md`；`apis/` 同步到 `API_DIR` 并渲染 `*.json`。
- 增量覆盖，不删除目标目录多出来的文件；目标目录若已有旧 `README.md` 需人工删除。
- 不自动重启 Groot，只打印生效提示与健康检查命令；需要向用户确认后重启（Web 界面
  「设置 → 集群管理 → 重启」，或命令行向监督进程发 SIGTERM 后按原方式启动 `groot`，再用
  `$GROOT_URL/web/health` 确认恢复）。`skills/` 下一次请求即生效，无需重启。
- 未知目标（没有 `<agent>/agent.md`）报错退出。

## 5. 可选：生成 api-proxy Skill（`gen-skills.sh`，需 limbs）

```bash
./ga gen-skills <agent>                # 生成 apis/ 下全部 API 的 Skill
./ga gen-skills <agent> api_a api_b    # 只生成列出的 API（未知名报错，不会部分生成）
```

- 先把 `apis/*.json` 的 `__VAR__` 渲染到临时目录（源文件保持占位符），再调用
  `"$LIMBS_BIN" api-proxy gen-skills --api-dir <tmp> --output-dir <agent>/skills --server-name api-proxy`。
- 需要 `.groot-agent.yaml` 的 `LIMBS_BIN` 指向可执行文件；未安装 limbs 时不要走这条路，改用手写 Skill 或通用 MCP。
- 生成的 `SKILL.md` 带生成标记，不要手改；只给需要的 Agent 生成，避免不相关 API 进入上下文。

## 6. 校验（`check.sh`）

- `./ga check` 校验所有一级目录含 `agent.md` 的 Agent 与 `apis/*.json`；`./ga check <agent>`
  只校验指定 Agent。
- 覆盖：Agent 命名、`agent.md` frontmatter（description 非空、agents 不含自身/`groot`）、
  Skill 目录名/`name`/`description`、MCP JSON 合法/name 唯一/`isActive` 显式 `true`/`type`/
  stdio `command` 合规（`__VAR__` 占位符、标准系统命令或 PATH 命令名）、远程 MCP 有 `baseUrl`、
  API 字段与参数模板一致性、`required`/`default` 互斥、
  `auth` 不接受 `${param}`、README 7 个核心章节、`description`/README 不得残留 `TODO` 或 `@AGENT_NAME@` 占位、
  密钥特征与机器绝对路径扫描、顶层必须是 JSON 对象、占位符在配置中已定义。
- 每个问题输出 `[FAIL] ...`；无问题输出 `结果: 通过`，否则 `结果: 失败` 并退出 1。

## 7. 冒烟（`smoke.sh`）

```bash
./ga smoke                              # 测默认 Agent groot
./ga smoke <agent>
GROOT_API_KEY=<key> GROOT_SESSION=<cookie> ./ga smoke <agent>
```

三层（凭证优先级：环境变量 > `.groot-agent.yaml`）：

1. 健康检查（免认证）：`GET /web/health`；任一 MCP 带 `error` 即失败。
2. API 层（`GROOT_API_KEY`）：`GET /models`、一次 `POST /chat/completions`（带 `agent_name`）。
3. Web 层（`GROOT_SESSION`，Web 登录 Cookie）：`GET /web/tools`、`GET /web/skills`
   （带 `X-Agent-Name: <agent>`）。

- 缺凭证的层打印「跳过」；最终输出 `结果: 部分通过（跳过 N 层；跳过不等于通过）`，退出码 0；
  全部层都执行且通过才是 `结果: 通过`；任一层失败输出 `结果: 失败` 并退出 1。
- 依赖 `curl`、`jq`。Web 登录 Cookie 从浏览器 `/ui/` 登录后复制，只放环境变量，不写文件。

## 8. 删除 Agent（`remove-agent.sh`）

```bash
./ga remove <agent>          # 只打印将删除的路径与提醒
./ga remove <agent> --yes    # 删除工作区目录与 $GROOT_HOME/agents/<agent>
```

- 删除前确认目录含 `agent.md`；`groot` 与非法名拒绝；不删除全局 `apis/*.json`。
- 删除后提醒用户手工清理不再使用的 `apis/*.json` 并重启 Groot。

## 排错速查

| 现象 | 先查什么 |
|------|----------|
| 部署报 `未定义的配置变量: X` / `配置变量为空: X` | `.groot-agent.yaml` 是否漏填该变量（模板是否旧版） |
| `/web/health` 的 MCP `tools_count: 0` 且带 `error` | 该 MCP 的 `command` 渲染路径是否可执行；若为 limbs api-proxy，再查 `API_DIR` 是否可读、共享目录内其他 API 的凭证变量是否为空 |
| 部署后改动不生效 | `agent.md`/`mcp/`/`apis/` 是否忘了重启 Groot；`skills/` 无需重启 |
| `/chat/completions` 返回 401 | `GROOT_API_KEY` 是否有效；请求路径不要加 `/v1` |
| `/web/tools` 返回 401 | 该接口只认 Web 登录 Cookie（`GROOT_SESSION`），不认 API Key |
| `/web/tools` 缺少某 MCP 工具 | `isActive` 是否显式 `true`；`name` 是否与文件名一致；是否重启 Groot |
| Skill 未按预期加载 | `skills/<name>/SKILL.md` 是否一级目录；frontmatter `name` 是否与目录一致；`description` 是否写清触发场景 |
| `gen-skills` 报错未知 API 名 | API 名取 `apis/*.json` 的 `name` 字段（不是文件名）；该命令需要 limbs |
| api-proxy 生成后工具未出现 | `apis/` 是否部署到 `API_DIR`；生成后是否重启 Groot |
| `check` 报 `auth 值不接受单 $ 的参数模板` | 认证改用 `$${ENV_VAR}`，由 MCP `env` 注入 |
| `check` 报 `疑似含密钥` | 手册里删除真实值改用 `<your-xxx>` 占位；先脱敏再提交 |

## 发布前检查清单

- [ ] `agent.md` 有非空 `description`，`agents` 不含自身/`groot`，不需要委派时显式写了 `agents: []`；
  正文未写委派内容（`call_agent`、`agent_name`/`task`、可委派名单、路由说明、「委派要求」）；
  Skill `name` 与目录一致、`description` 写清触发场景。
- [ ] `mcp/*.json` 的 `isActive` 显式为 `true`；`command` 用 `__VAR__` 占位符或标准系统命令；
  远程 MCP 有 `baseUrl`；同 Agent 内 `name` 唯一。
- [ ] 使用 limbs api-proxy 时：`apis/*.json` 的 `${param}` 已在 `parameters` 声明、`required` 与 `default` 不并存、`auth` 用 `$${ENV_VAR}`；改过后重新运行 `gen-skills`，生成的 `SKILL.md` 未被手改。
- [ ] 资产里每个 `__VAR__` 占位符都在 `.groot-agent.yaml` 有同名且非空的变量（上限/清单由该 MCP 或资产自己决定，不要求特定的变量名）。
- [ ] `./ga check` 通过；README 7 个核心章节齐全、与资产一致、无密钥与机器路径。
- [ ] `./ga deploy` 成功并已提醒重启 Groot；`./ga smoke` 通过（跳过的层已明确说明）。
- [ ] 未提交 `.groot-agent.yaml` 与任何真实密钥（新增变量只需写在本机 `.groot-agent.yaml` 并在手册第 4 节说明变量名与获取途径）。
- [ ] 开发过程按 Superpowers 流程执行（设计 → 计划 → TDD → 验证 → 评审）。
